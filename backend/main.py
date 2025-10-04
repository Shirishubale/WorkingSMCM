from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, APIRouter
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base, SessionLocal
from models import User
from models import Post as PostModel
from auth import hash_password, verify_password, create_access_token, get_current_user
from moderation import moderate_text, moderate_image
from schemas import UserCreate, UserLogin, PostCreate, Post
from typing import List



from fastapi.staticfiles import StaticFiles                         #added




Base.metadata.create_all(bind=engine)
app = FastAPI()
router = APIRouter()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],              
    allow_credentials=True,
    allow_methods=["*"],              
    allow_headers=["*"],              
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")                 #added

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()




@app.get("/")                                           #added
def read_root():
    return {"message": "Server is running "}





@app.post("/signup/")
def signup(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=user.username).first():
        raise HTTPException(400, "Username already taken")
    u = User(
        username=user.username,
        email=user.email,
        hashed_pw=hash_password(user.password)
    )
    db.add(u); db.commit()
    return {"msg": "user created"}

@app.post("/login/")
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=data.username).first()
    if not user or not verify_password(data.password, user.hashed_pw):
        raise HTTPException(401, "Invalid credentials")
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/posts/", response_model=List[Post])
def read_posts(db: Session = Depends(get_db)):
    posts = (
        db
        .query(PostModel)
        .filter(PostModel.is_flagged == False)
        .order_by(PostModel.created_at.desc())
        .all()
    )
    return posts


@app.post("/posts/", response_model=Post)
async def create_post(
    text: str = Form(...),
    image: UploadFile = File(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    text_flag, text_score = moderate_text(text)

    image_flag = False
    img_label = img_score = None
    img_path = None
    if image:
        img_path = f"uploads/{image.filename}"
        with open(img_path, "wb") as f:
            f.write(await image.read())
        image_flag, img_label, img_score = moderate_image(img_path)

    is_flagged = text_flag or image_flag
    reasons = []
    if text_flag:
        reasons.append(f"toxic_text:{text_score:.2f}")
    if image_flag:
        reasons.append(f"image_label : {img_label}:{img_score:.2f}")

    db_post = PostModel(
        text=text,
        image_path=img_path,
        is_flagged=is_flagged,
        flag_reasons=",".join(reasons) if reasons else None,
        authod_id=current_user.id
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    if is_flagged:
        raise HTTPException(403, f"Content flagged: {','.join(reasons)}")

    return {
        "id": db_post.id,
        "text": db_post.text,
        "image_path": db_post.image_path,
        "created_at": db_post.created_at,
        "author": {"username": current_user.username},
        "is_flagged": db_post.is_flagged,
        "flag_reasons": db_post.flag_reasons,
    }


