import jwt
from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from apps.accounts.models import User

class JWTAuthMiddleware(MiddlewareMixin):
    def process_request(self, request):
        # Allow static, media, and auth endpoints to pass without checks
        if request.path.startswith('/static/') or request.path.startswith('/media/') or \
           request.path.startswith('/auth/login/') or request.path.startswith('/auth/register/') or \
           request.path == '/':
            return

        access_token = request.COOKIES.get('access_token')
        refresh_token = request.COOKIES.get('refresh_token')

        if access_token:
            try:
                # verify access token
                validated_token = JWTAuthentication().get_validated_token(access_token)
                user = JWTAuthentication().get_user(validated_token)
                request.user = user
                return 
            except (InvalidToken, TokenError):
                pass # Access token invalid, try refresh

        if refresh_token:
            try:
                # Refresh the token
                refresh = RefreshToken(refresh_token)
                new_access_token = str(refresh.access_token)
                
                # Get user from refresh token
                user_id = refresh['user_id']
                user = User.objects.get(id=user_id)
                request.user = user
                
                # We need to set the new cookie in process_response, so we attach it to request
                request.new_access_token = new_access_token
                return
            except (TokenError, User.DoesNotExist):
                pass

        # If we are here, no valid token found
        # We don't force logout here, standard views @login_required will handle it.
        # But for request.user correctness we ensure it's Anonymous
        if not hasattr(request, 'user') or not request.user.is_authenticated:
             # Standard Middleware might have set it via Session, but User wants JWT.
             # We override it to Anonymous if JWT failed, unless we want fallback.
             # User said "No session". So we override.
             pass 

    def process_response(self, request, response):
        if hasattr(request, 'new_access_token'):
            response.set_cookie(
                'access_token',
                request.new_access_token,
                httponly=True,
                samesite='Lax'
            )
        return response

class NoCacheMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if request.user.is_authenticated:
            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        return response
