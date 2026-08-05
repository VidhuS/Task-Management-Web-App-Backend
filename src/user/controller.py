from src.user.dtos import UserSchema , LoginSchema
from sqlalchemy.orm import Session
from src.user.models import UserModel
from fastapi import HTTPException , status , Request , BackgroundTasks
from pwdlib import PasswordHash
from src.utils.settings import settings
from datetime import datetime,timedelta
import jwt 
from jwt import InvalidTokenError
from src.utils.mail import send_email


password_hash = PasswordHash.recommended()


def get_password_hash(password):
    return password_hash.hash(password)

def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)

async def register(body: UserSchema, db: Session ,bg_task:BackgroundTasks):
    # Username and email uniqueness checks can be added here before saving to the database.
    is_user= db.query(UserModel).filter((UserModel.username==body.username)).first()
    if is_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    is_user= db.query(UserModel).filter((UserModel.email==body.email)).first()
    if is_user:
        raise HTTPException(status_code=400, detail="Email already exists")

    hash_password = get_password_hash(body.password)

    new_user = UserModel(
        name=body.name, 
        username=body.username,
        hash_password= hash_password,
        email=body.email
        )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    ### Send Email Confirmation 
    res=await send_email([new_user.email])
    bg_task.add_task(send_email,[new_user.email])
    print(res)
    return new_user


def login_user(body:LoginSchema,db:Session):
    user= db.query(UserModel).filter((UserModel.username==body.username)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Wrong User Name")
    
    if not verify_password(body.password , user.hash_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Wrong Password")

    ## encode has 3 parameters - Payload , Secret_Key and Algorithm
    exp_time = datetime.now() + timedelta(minutes=settings.EXP_TIME)

    token = jwt.encode({"_id":user.id,"exp":exp_time.timestamp()},settings.SECRET_KEY,settings.ALGORITHM)

    return {"token":token}


def is_authenticate(request:Request ,db:Session):
    try:
        token=request.headers.get("authorization")
        if not token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='You are Un Authorized')

        token = token.split(" ")[-1]

        data = jwt.decode(token,settings.SECRET_KEY,settings.ALGORITHM)
        user_id = data.get("_id")
        exp_time = data.get("exp")

        current_time = datetime.now().timestamp()

        if current_time > exp_time:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='You are Un Authorized')

        user= db.query(UserModel).filter((UserModel.id==user_id)).first()

        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='You are Un Authorized')

        return user
    except InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='You are Un Authorized')

