from django.contrib import admin
from .models import Category, SubCategory, Product, Cart, CartItem, Order, OrderItem


# --- Category Admin ---
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'slug', 'created_at')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}  # auto-generate slug from name
    ordering = ('name',)


# --- SubCategory Admin ---
@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'slug', 'created_at')
    list_filter = ('category',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}  # auto-generate slug from name
    ordering = ('category', 'name')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id','name','price','stock','is_active')

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('id','uuid','user','created_at')

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('cart','product','qty')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_id','user','status','total_amount','created_at')

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order','product','qty','price')
