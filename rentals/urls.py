from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("rent/", views.rent, name="rent"),
    path("rent/<int:pk>/", views.listing_detail, name="listing_detail"),
    path("about/", views.about, name="about"),
    path("post/", views.post_listing, name="post"),
    path("dashboard/", views.my_listings, name="dashboard"),
    path("wishlist/", views.wishlist, name="wishlist"),
    path("wishlist/<int:pk>/toggle/", views.toggle_wish, name="toggle_wish"),
]
