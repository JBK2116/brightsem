from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from src.authentication.service import AuthService
from src.email.exceptions import EmailSendError
from src.token.verify_email.exceptions import VerifyEmailTokenDuplicateError
from src.user.exceptions import UserAlreadyExistsError
lazy from src.authentication.schemas.signup import SignupRequest
lazy from src.config.database import AsyncSessionDep, DatabaseExceptionError

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    redirect_slashes=True,
    include_in_schema=True,
    strict_content_type=True,
)


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    response_class=JSONResponse,
    summary="User Signup",
    description="Endpoint for user signup",
    response_description="Returns a message indicating the result of the signup operation",
)
async def signup(db: AsyncSessionDep, signup_request: SignupRequest) -> JSONResponse:
    try:
        await AuthService(db).signup(body=signup_request)
        return JSONResponse(
            content={"message": "User created successfully"}, status_code=status.HTTP_201_CREATED
        )
    except UserAlreadyExistsError:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "message": "User already exists",
            },
        )
    except VerifyEmailTokenDuplicateError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "message": "Internal Server Error",
            },
        )
    except EmailSendError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "message": "Internal Server Error",
            },
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "message": "Internal Server Error",
            },
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
