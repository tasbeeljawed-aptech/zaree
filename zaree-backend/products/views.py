# products/views.py
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth.models import User
from .models import Product, Cart, CartItem, Order, OrderItem
from .serializers import (ProductSerializer, CartSerializer, AddCartItemSerializer,
                          CartItemSerializer, UserSerializer, OrderSerializer)

# add near top of products/views.py
from rest_framework import generics
from .serializers import UserSerializer

class UserRegistrationView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]


# Product views
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

# Cart views
class CartViewSet(viewsets.ViewSet):
    permission_classes = [permissions.AllowAny]

    def create(self, request):
        """
        Create a new cart (returns uuid). If user is authenticated, link cart to user.
        """
        user = request.user if request.user.is_authenticated else None
        cart = Cart.objects.create(user=user)
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        """
        Retrieve cart by uuid (pk is uuid).
        """
        cart = get_object_or_404(Cart, uuid=pk)
        serializer = CartSerializer(cart)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def add_item(self, request, pk=None):
        """
        Add product to cart.
        POST body: { "product_id": 1, "qty": 2 }
        """
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product_id = serializer.validated_data['product_id']
        qty = serializer.validated_data.get('qty', 1)
        cart = get_object_or_404(Cart, uuid=pk)
        product = get_object_or_404(Product, pk=product_id, is_active=True)
        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'qty': qty})
        if not created:
            cart_item.qty += qty
            cart_item.save()
        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def remove_item(self, request, pk=None):
        """
        Remove product or reduce qty.
        body: { "product_id": 1, "qty": 1 } or omit qty to remove entirely
        """
        product_id = request.data.get('product_id')
        qty = request.data.get('qty', None)
        cart = get_object_or_404(Cart, uuid=pk)
        item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
        if qty:
            if item.qty <= int(qty):
                item.delete()
            else:
                item.qty -= int(qty)
                item.save()
        else:
            item.delete()
        return Response(CartSerializer(cart).data)

    @action(detail=True, methods=['post'])
    def clear(self, request, pk=None):
        cart = get_object_or_404(Cart, uuid=pk)
        cart.items.all().delete()
        return Response({"detail":"cart cleared"}, status=status.HTTP_200_OK)

# Order views
from rest_framework.permissions import IsAuthenticated


class OrderViewSet(viewsets.GenericViewSet):
    """
    Handles authenticated user's orders:
    - list: all orders of the user
    - retrieve: a single order by UUID
    - create: place a new order from a cart
    """
    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer
    queryset = Order.objects.all()

    def list(self, request):
        qs = Order.objects.filter(user=request.user).order_by('-created_at')
        serializer = OrderSerializer(qs, many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        """
        Retrieve a single order by order_id (UUID)
        """
        order = get_object_or_404(Order, order_id=pk, user=request.user)
        serializer = OrderSerializer(order)
        return Response(serializer.data)

    def create(self, request):
        """
        Place a new order from a cart.
        Expected body:
        {
            "cart_uuid": "<cart-uuid>",
            "shipping_address": "address string"
        }
        Payment method defaults to COD.
        """
        cart_uuid = request.data.get('cart_uuid')
        shipping_address = request.data.get('shipping_address', '')

        if not cart_uuid:
            return Response({"detail": "cart_uuid is required"}, status=status.HTTP_400_BAD_REQUEST)

        cart = get_object_or_404(Cart, uuid=cart_uuid)

        if cart.items.count() == 0:
            return Response({"detail": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        # Use atomic transaction to avoid partial order creation
        with transaction.atomic():
            total = cart.total_price()

            # Create the order
            order = Order.objects.create(
                user=request.user,
                cart=cart,
                total_amount=total,
                payment_method='COD',
                shipping_address=shipping_address
            )

            # Copy cart items to order items
            for item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    qty=item.qty,
                    price=item.product.get_effective_price()
                )

            # Clear cart after ordering
            cart.items.all().delete()

        serializer = OrderSerializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

# Public order tracking endpoint
from rest_framework.views import APIView

class PublicOrderTrack(APIView):
    permission_classes = [permissions.AllowAny]
    def get(self, request):
        """
        Track order by order_id (UUID)
        GET params: ?order_id=<uuid>
        """
        order_id = request.query_params.get('order_id')
        if not order_id:
            return Response({"detail":"order_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            order = Order.objects.get(order_id=order_id)
        except Order.DoesNotExist:
            return Response({"detail":"Order not found"}, status=status.HTTP_404_NOT_FOUND)
        # Only return limited tracking info publicly
        data = {
            "order_id": str(order.order_id),
            "status": order.status,
            "created_at": order.created_at,
            "total_amount": order.total_amount
        }
        return Response(data)
