from django import forms

from .models import Note


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["title", "body"]

    def save(self, commit=True):
        # A summary and tags describe one particular version of the note.
        if self.has_changed():
            self.instance.summary = ""
            self.instance.tags = []
        return super().save(commit=commit)
