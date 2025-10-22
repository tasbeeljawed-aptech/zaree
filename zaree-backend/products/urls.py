# products/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet, CartViewSet, OrderViewSet, PublicOrderTrack
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import UserRegistrationView  # we'll define below or add simple function

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')

# CartViewSet is not a ModelViewSet; register manually with custom routes:
# We'll map cart create and retrieve endpoints manually:
from django.urls import re_path
from . import views

urlpatterns = [
    path('', include(router.urls)),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('register/', views.UserRegistrationView.as_view(), name='register'),
    path('cart/create/', views.CartViewSet.as_view({'post':'create'}), name='cart-create'),
    re_path(r'^cart/(?P<pk>[0-9a-f-]+)/$', views.CartViewSet.as_view({'get':'retrieve'}), name='cart-detail'),
    re_path(r'^cart/(?P<pk>[0-9a-f-]+)/add_item/$', views.CartViewSet.as_view({'post':'add_item'}), name='cart-add-item'),
    re_path(r'^cart/(?P<pk>[0-9a-f-]+)/remove_item/$', views.CartViewSet.as_view({'post':'remove_item'}), name='cart-remove-item'),
    re_path(r'^cart/(?P<pk>[0-9a-f-]+)/clear/$', views.CartViewSet.as_view({'post':'clear'}), name='cart-clear'),

    path('orders/', views.OrderViewSet.as_view({'get':'list','post':'create'}), name='order-list-create'),
    re_path(r'^orders/(?P<pk>[0-9a-f-]+)/$', views.OrderViewSet.as_view({'get':'retrieve'}), name='order-detail'),
    path('orders/track/', PublicOrderTrack.as_view(), name='order-track'),
]
