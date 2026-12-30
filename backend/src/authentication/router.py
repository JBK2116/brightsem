from fastapi import APIRouter, Request, Response, status
from fastapi.responses import JSONResponse
from src.authentication.exceptions import ResendVerificationEmailError
from src.authentication.service import AuthService
from src.config.settings import get_settings
from src.email.exceptions import EmailSendError
from src.token.exceptions import InvalidJWTError
from src.token.reset_password.exceptions import ResetPasswordTokenInvalidError
from src.token.verify_email.exceptions import (
    VerifyEmailTokenDuplicateError,
    VerifyEmailTokenInvalidError,
)
from src.user.exceptions import UserAlreadyExistsError, UserInvalidCredentialsError
lazy from src.authentication.annotations import (
    _ResetPasswordTokenQuery,
    _VerifyEmailTokenQuery,
)
lazy from src.authentication.schemas.login import LoginRequest
lazy from src.authentication.schemas.resend_verification_email import ResendVerificationEmailRequest
lazy from src.authentication.schemas.reset_password import ResetPasswordRequest
lazy from src.authentication.schemas.signup import SignupRequest
lazy from src.config.database import AsyncSessionDep, DatabaseExceptionError
lazy from src.token.annotations import Claims
lazy from src.user.schemas import UserResponse

settings = get_settings()

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    redirect_slashes=True,
    include_in_schema=True,
    strict_content_type=True,
)

# These are the paths that do not require authentication, via the JwtMiddleware.
_ALLOW_LIST_PATHS = [
    "/api/auth/signup",
    "/api/auth/login",
    "/api/auth/verify-email",
    "/api/auth/resend",
    "/api/auth/forgot-password",
    "/api/auth/reset-password",
    "/api/auth/logout",
    "/api/auth/refresh",
]

if settings.IS_DEV:
    _EXTRA_PATHS = [
        "/docs",
        "/redoc",
        "/openapi.json",
        "/docs/oauth2-redirect",
    ]
    _ALLOW_LIST_PATHS.extend(_EXTRA_PATHS)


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


@router.post(
    path="/verify-email",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    summary="Verify Email",
    description="Endpoint for verifying a user's email address using a verification token.",
    response_description="Returns the result of the email verification process.",
)
async def verify_email(db: AsyncSessionDep, token: _VerifyEmailTokenQuery) -> JSONResponse:
    try:
        await AuthService(db).verify_email(raw_token=token)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": "Email verified successfully"},
        )
    except VerifyEmailTokenInvalidError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Invalid verification token"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )


@router.post(
    path="/resend",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    summary="Resend Verification Email",
    description="Endpoint for resending a verification email to an existing user by email address.",
    response_description="Returns the result of the resend verification email process.",
)
async def resend_verification_email(
    db: AsyncSessionDep, payload: ResendVerificationEmailRequest
) -> JSONResponse:
    try:
        await AuthService(db).resend_verification_email(email=payload.email)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": "Verification email resent successfully"},
        )
    except ResendVerificationEmailError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Failed to resend verification email"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except EmailSendError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )


@router.post(
    path="/forgot-password",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    summary="Forgot Password",
    description="Endpoint for initiating the forgot password process.",
    response_description="Returns the result of the forgot password process.",
)
async def forgot_password(
    db: AsyncSessionDep, payload: ResendVerificationEmailRequest
) -> JSONResponse:
    try:
        await AuthService(db).forgot_password(email=payload.email)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": "Password reset email sent successfully"},
        )
    except ResendVerificationEmailError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Failed to send password reset email"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )


@router.post(
    path="/login",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    response_model=None,
    summary="User Login",
    description="Endpoint for user login",
    response_description=(
        "Returns the authenticated user's information along with access and refresh tokens."
    ),
)
async def login(
    db: AsyncSessionDep, response: Response, payload: LoginRequest
) -> UserResponse | JSONResponse:
    try:
        return await AuthService(db).login(response=response, payload=payload)
    except UserInvalidCredentialsError:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "Invalid credentials"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )


@router.post(
    path="/reset-password",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    summary="Reset Password",
    description="Endpoint for resetting a user's password using a reset password token.",
    response_description=(
        "Returns the result of the password reset process, whether the operation was successful."
    ),
)
async def reset_password(
    db: AsyncSessionDep, payload: ResetPasswordRequest, token: _ResetPasswordTokenQuery
) -> JSONResponse:
    try:
        await AuthService(db).reset_password(payload=payload, raw_token=token)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": "Password reset successfully"},
        )
    except ResetPasswordTokenInvalidError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Invalid reset token"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )


@router.post(
    path="/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Logout",
    description="Endpoint for logging out a user by invalidating their jwt cookies.",
    response_description=("Returns a message indicating the result of the logout operation."),
)
async def logout(db: AsyncSessionDep, request: Request, response: Response) -> Response:
    try:
        await AuthService(db).logout(request=request, response=response)
        response.status_code = status.HTTP_204_NO_CONTENT
        return response
    except DatabaseExceptionError:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return response
    except Exception:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return response


@router.post(
    path="/refresh",
    status_code=status.HTTP_200_OK,
    response_class=Response,
    summary="Refresh JWT Tokens",
    description="Endpoint for refreshing JWT tokens using a valid refresh token.",
    response_description=(
        "Returns the new access and refresh tokens if the refresh operation is successful."
    ),
)
async def refresh_token(db: AsyncSessionDep, request: Request, response: Response) -> Response:
    try:
        await AuthService(db).refresh(request=request, response=response)
        response.status_code = status.HTTP_200_OK
        return response
    except InvalidJWTError:
        response.status_code = status.HTTP_401_UNAUTHORIZED
        return response
    except DatabaseExceptionError:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return response
    except Exception:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return response


@router.post(
    path="/me",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    response_model=None,
    summary="Get Current User Details",
    description="Endpoint for retrieving the details of the currently authenticated user.",
    response_description=(
        "Returns the authenticated user's information if the request is successful."
    ),
)
async def get_me(db: AsyncSessionDep, claims: Claims) -> UserResponse | JSONResponse:
    try:
        return await AuthService(db).me(claims=claims)
    except InvalidJWTError:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"message": "Invalid or expired token"},
        )
    except DatabaseExceptionError:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"message": "Internal Server Error"},
        )
