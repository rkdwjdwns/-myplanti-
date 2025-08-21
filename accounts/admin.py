from django.contrib import admin
from .models import (
    Flower, Plant, FlowerDetail,
    Member, BoardPost, BoardComment,
)  # 관리자에서 사용할 모델들

# 관리자 페이지에 Flower 모델을 등록합니다.
@admin.register(Flower)
class FlowerAdmin(admin.ModelAdmin):
    list_display = ('date', 'name_kr', 'meaning', 'scientific_name')
    search_fields = ('name_kr', 'scientific_name')

# 관리자 페이지에 Plant 모델을 등록합니다.
@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

# 상세 정보(콘텐츠/기르기) 테이블 등록
@admin.register(FlowerDetail)
class FlowerDetailAdmin(admin.ModelAdmin):
    list_display = ('flower',)
    search_fields = ('flower__name_kr',)

# 간단 회원
@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'email')
    search_fields = ('name', 'email')

# 게시글
@admin.register(BoardPost)
class BoardPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'created_at')
    search_fields = ('title', 'author__name', 'author__email')
    list_select_related = ('author',)

# 댓글
@admin.register(BoardComment)
class BoardCommentAdmin(admin.ModelAdmin):
    list_display = ('post', 'author', 'created_at')
    search_fields = ('post__title', 'author__name', 'author__email', 'body')
    list_select_related = ('post', 'author')