from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('<int:product_id>/', views.review_list, name='review_list'),
    path('<int:product_id>/submit/', views.submit_review, name='submit_review'),
]
