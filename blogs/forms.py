"""Two separate ModelForms: one for creating, one for editing a post."""
from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """19-1: form used by the 'new post' page."""

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        labels = {'title': '标题', 'text': '正文'}
        help_texts = {'title': '不超过 200 字', 'text': '写下今天想记录的内容'}
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': '给文章起个标题'}),
            'text': forms.Textarea(attrs={'rows': 8, 'placeholder': '正文内容…'}),
        }

    def clean_title(self):
        # Boundary handling: CharField(required=True) already rejects "", but
        # a whitespace-only title must not pass either.
        title = (self.cleaned_data.get('title') or '').strip()
        if not title:
            raise forms.ValidationError('标题不能只包含空白字符。')
        return title

    def clean_text(self):
        text = (self.cleaned_data.get('text') or '').strip()
        if not text:
            raise forms.ValidationError('正文不能为空。')
        return text


class BlogPostEditForm(forms.ModelForm):
    """19-1/19-5: a distinct form bound to an existing post instance.

    `owner` and `date_added` are deliberately excluded: editing a post must
    never change its author or its chronological position.
    """

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        labels = {'title': '标题', 'text': '正文'}
        help_texts = {'title': '修改后仍需在 200 字以内', 'text': '修改正文，作者与添加时间保持不变'}
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': '文章标题'}),
            'text': forms.Textarea(attrs={'rows': 8}),
        }

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()
        if not title:
            raise forms.ValidationError('标题不能只包含空白字符。')
        return title

    def clean_text(self):
        text = (self.cleaned_data.get('text') or '').strip()
        if not text:
            raise forms.ValidationError('正文不能为空。')
        return text
