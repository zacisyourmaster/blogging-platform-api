from fastapi import FastAPI, HTTPException, status, Depends, Response
from pydantic import BaseModel, Field, ValidationError
from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
import models
from db import engine, get_db

app = FastAPI()

models.Base.metadata.create_all(bind=engine)


class PostCreate(BaseModel):
    # id: Optional[int] = None
    title: str
    content: str
    category: str
    tags: List[str] = []
    # created_at: Optional[datetime] = None
    # updated_at: Optional[datetime] = None

class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime


# Create a new blog post
@app.post("/posts", status_code=status.HTTP_201_CREATED, response_model=PostResponse)
def create_post(post: PostCreate, db: Session = Depends(get_db)):
    try:
        new_post = models.Post(**post.model_dump())

        db.add(new_post)
        db.commit()
        db.refresh(new_post)

        return new_post
    except ValidationError as ve:
        raise HTTPException( status_code=status.HTTP_400_BAD_REQUEST)


# Update an existing blog post
@app.put("/posts/{id}", status_code=status.HTTP_200_OK, response_model=PostResponse)
def update_post(id: int, updated_post: PostCreate, db: Session = Depends(get_db)):
    try:
        post_query = db.query(models.Post).filter(models.Post.id == id)

        post = post_query.first()

        if post == None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Post with id: {id}: DOES NOT EXIST",
            )

        post_query.update(**updated_post.model_dump(), synchronize_session=False)
        db.commit()

        return post_query.first()
    
    except ValidationError as ve:
        raise HTTPException( status_code=status.HTTP_400_BAD_REQUEST)

# Delete an existing blog post
@app.delete("/posts/{id}")
def delete_post(id: int, db: Session = Depends(get_db)):
    post = db.query(models.Post).filter(models.Post.id == id)

    if post.first() == None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with id: {id}: DOES NOT EXIST",
        )

    post.delete(synchronize_session=False)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Get all blog posts
@app.get("/posts", response_model=List[PostResponse])
def get_all_posts(db: Session = Depends(get_db)):
    posts = db.query(models.Post).all()
    return posts


# Get a single blog post
@app.get("/posts/{id}", response_model=PostResponse)
def get_post(id: int, db: Session = Depends(get_db)):
    post = db.query(models.Post).filter(models.Post.id == id)

    if post.first() == None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with id: {id}: DOES NOT EXIST",
        )

    return post.first()


# Filter blog posts by a search term
@app.get("/posts/", response_model=List[PostResponse])
def filter_posts(term: str, db: Session = Depends(get_db)):
    posts = db.query(models.Post).filter(
            or_(
                models.Post.title.contains(term),
                models.Post.content.contains(term),
                models.Post.category.contains(term),
            )
        ).all()

    return posts
