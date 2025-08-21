from django.urls import path
from django.views.generic import RedirectView
from .views import (
    plant_list, flower_detail, signup_view, index_view, main_search_view,
    flower_show, api_today_flower, api_flower_stories, flower_by_date, api_airplant_random,
    api_month_flowers,
    api_signup, api_login, api_logout, api_check_email, api_me, api_bouquet_suggest,
    api_posts, api_post_detail, api_post_create, api_post_delete, api_comment_create, api_post_update
)

urlpatterns = [
    path('', main_search_view, name='main_search'),
    path('index/', index_view, name='index'),
    # 레거시 정적 경로 호환
    path('index/signup.html', RedirectView.as_view(pattern_name='signup', permanent=False)),
    path('signup.html', RedirectView.as_view(pattern_name='signup', permanent=False)),
    path('index/index.html', RedirectView.as_view(pattern_name='index', permanent=False)),
    path('index/login.html', RedirectView.as_view(pattern_name='index', permanent=False)),
    path('signup/', signup_view, name='signup'),
    path('plants/', plant_list, name='plant_list'),
    path('flower_detail/', flower_detail, name='flower_detail'),
    path('flower/<int:pk>/', flower_show, name='flower_show'),
    path('flower/by-date/<int:mm>/<int:dd>/', flower_by_date, name='flower_by_date'),
    # APIs
    path('api/today_flower/', api_today_flower, name='api_today_flower'),
    path('api/month_flowers/', api_month_flowers, name='api_month_flowers'),
    path('api/flower_stories/', api_flower_stories, name='api_flower_stories'),
    # Auth
    path('api/auth/signup/', api_signup, name='api_signup'),
    path('api/auth/login/', api_login, name='api_login'),
    path('api/auth/logout/', api_logout, name='api_logout'),
    path('api/auth/check_email/', api_check_email, name='api_check_email'),
    path('api/auth/me/', api_me, name='api_me'),
    path('api/bouquet_suggest/', api_bouquet_suggest, name='api_bouquet_suggest'),
    # Board
    path('api/board/posts/', api_posts, name='api_posts'),
    path('api/board/posts/<int:post_id>/', api_post_detail, name='api_post_detail'),
    path('api/board/posts/create/', api_post_create, name='api_post_create'),
    path('api/board/posts/<int:post_id>/delete/', api_post_delete, name='api_post_delete'),
    path('api/board/posts/<int:post_id>/update/', api_post_update, name='api_post_update'),
    path('api/board/posts/<int:post_id>/comments/create/', api_comment_create, name='api_comment_create'),
    path('api/airplant_random/', api_airplant_random, name='api_airplant_random'),
    path('main/', main_search_view, name='main'),
]