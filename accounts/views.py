from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status, viewsets
from jose import jwt
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
import requests
from .serializers import UserSerializer

AUTH0_DOMAIN = "dev-poqy4spjbjwnqvdy.us.auth0.com"
API_AUDIENCE = "https://dev-poqy4spjbjwnqvdy.us.auth0.com/api/v2/"
ALGORITHMS = ["RS256"]

User = get_user_model()

@api_view(["POST"])
@permission_classes([AllowAny])
def verify_token(request):
    token = request.data.get("token")
    if not token:
        return Response({"error": "Token missing"}, status=status.HTTP_400_BAD_REQUEST)

    jwks_url = f"https://{AUTH0_DOMAIN}/.well-known/jwks.json"
    jwks = requests.get(jwks_url).json()
    unverified_header = jwt.get_unverified_header(token)

    rsa_key = next(
        (
            {
                "kty": key["kty"],
                "kid": key["kid"],
                "use": key["use"],
                "n": key["n"],
                "e": key["e"],
            }
            for key in jwks["keys"]
            if key["kid"] == unverified_header["kid"]
        ),
        None,
    )

    if not rsa_key:
        return Response({"error": "RSA key not found"}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=ALGORITHMS,
            audience=API_AUDIENCE,
            issuer=f"https://{AUTH0_DOMAIN}/",
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_401_UNAUTHORIZED)

    
    user_email = (
        payload.get("https://attendance-api.com/email")
        or payload.get("email")
    )
    if not user_email:
        return Response({"error": "Email not found in token"}, status=status.HTTP_400_BAD_REQUEST)

  
    user, created = User.objects.get_or_create(email=user_email)

    token_obj, _ = Token.objects.get_or_create(user=user)

    return Response(
        {
            "message": "User verified successfully",
            "email": user_email,
            "auth_token": token_obj.key,
            "is_new_user": created,
        },
        status=status.HTTP_200_OK,
    )

class UserViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)
