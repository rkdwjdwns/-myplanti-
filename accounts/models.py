from django.db import models

class Flower(models.Model):
    """
    꽃 정보를 저장하는 모델.
    date: 기념일 날짜 ('MM-DD' 형식)
    name_kr: 꽃 이름 (한글)
    meaning: 꽃말 (텍스트)
    scientific_name: 학명
    image: 꽃 이미지 파일 (ImageField)
    """
    date = models.CharField(max_length=5)
    name_kr = models.CharField(max_length=50)
    meaning = models.TextField(blank=True)
    scientific_name = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to='flowers/', blank=True, null=True)

    def __str__(self):
        return f"{self.date} - {self.name_kr}"

class Plant(models.Model):
    """
    일반 식물 정보를 저장하는 모델.
    """
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class FlowerDetail(models.Model):
    """
    원예원 상세 페이지에서 수집한 부가 정보 저장용 모델.
    content: '내 용' 섹션 전문
    growing: '기르기' 섹션 전문
    """
    flower = models.OneToOneField(Flower, on_delete=models.CASCADE, related_name='detail')
    content = models.TextField(blank=True)
    growing = models.TextField(blank=True)

    def __str__(self):
        return f"{self.flower.name_kr} 상세"


# --- 게시판/회원 ---
class Member(models.Model):
    """간단 회원 모델: 회원가입 화면의 필드(name, email, password)만 보유.
    password는 해시(예: PBKDF2)를 저장한다.
    """
    name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)

    def __str__(self):
        return f"{self.name} <{self.email}>"


class BoardPost(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    author = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='posts')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} by {self.author.name}"


class BoardComment(models.Model):
    post = models.ForeignKey(BoardPost, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='comments')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Comment({self.author.name}) on {self.post_id}"