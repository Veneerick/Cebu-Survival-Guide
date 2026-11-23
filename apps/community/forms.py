from django import forms

from .models import Comment, CommunityNote, Post, Report


class _Styled(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault('class', 'form-input')


class PostForm(_Styled):
    class Meta:
        model = Post
        fields = ['category', 'title', 'body']
        widgets = {'body': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Share what happened, with as much detail as you can.'}),
                   'title': forms.TextInput(attrs={'placeholder': 'A short, clear title'})}

    def clean_title(self):
        t = self.cleaned_data['title'].strip()
        if len(t) < 5:
            raise forms.ValidationError('Please write at least 5 characters.')
        return t

    def clean_body(self):
        b = self.cleaned_data['body'].strip()
        if len(b) < 20:
            raise forms.ValidationError('Please write at least 20 characters so others can judge it.')
        return b


class CommentForm(_Styled):
    class Meta:
        model = Comment
        fields = ['body']
        widgets = {'body': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add a comment'})}
        labels = {'body': 'Comment'}

    def clean_body(self):
        b = self.cleaned_data['body'].strip()
        if not b:
            raise forms.ValidationError('Comment cannot be empty.')
        return b


class NoteForm(_Styled):
    class Meta:
        model = CommunityNote
        fields = ['body', 'source_url']
        widgets = {'body': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add context or a correction. Stick to facts and cite a source.'}),
                   'source_url': forms.URLInput(attrs={'placeholder': 'https://source-link (recommended)'})}
        labels = {'body': 'Your note', 'source_url': 'Source link'}

    def clean_body(self):
        b = self.cleaned_data['body'].strip()
        if len(b) < 15:
            raise forms.ValidationError('Please write at least 15 characters.')
        return b


class ReportForm(_Styled):
    class Meta:
        model = Report
        fields = ['reason', 'details']
        widgets = {'details': forms.TextInput(attrs={'placeholder': 'Optional details'})}


class DeleteReasonForm(forms.Form):
    reason = forms.CharField(max_length=300, widget=forms.TextInput(
        attrs={'class': 'form-input', 'placeholder': 'Reason for removal (recorded in the moderation log)'}))
