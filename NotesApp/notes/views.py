from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import ai
from .forms import NoteForm, QuestionForm
from .models import Note


@require_GET
def note_list(request):
    query = request.GET.get("q", "").strip()[:200]
    sort = request.GET.get("sort", "newest")
    order = {"oldest": "created_at", "title": "title"}.get(sort, "-created_at")
    notes = Note.objects.order_by(order, "-pk")
    if query:
        notes = notes.filter(Q(title__icontains=query) | Q(body__icontains=query))
    return render(request, "notes/note_list.html", {
        "notes": notes, "query": query, "sort": sort,
        "list_view": request.GET.get("view") == "list",
    })


@require_GET
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)
    return render(request, "notes/note_detail.html", {"note": note, "form": QuestionForm()})


@require_http_methods(["GET", "POST"])
def note_form(request, pk=None):
    note = get_object_or_404(Note, pk=pk) if pk is not None else None
    data = request.POST if request.method == "POST" else None
    form = NoteForm(data, instance=note)
    if form.is_valid():
        note = form.save()
        messages.success(request, "Note updated." if pk else "Note created.")
        return redirect("note_detail", pk=note.pk)
    return render(request, "notes/note_form.html", {"form": form, "note": note})


@require_http_methods(["GET", "POST"])
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == "POST":
        if request.POST.get("confirm") != "yes":
            return redirect("note_detail", pk=pk)
        note.delete()
        messages.success(request, "Note deleted.")
        return redirect("note_list")
    return render(request, "notes/note_confirm_delete.html", {"note": note})


@require_POST
def note_ai(request, pk, action):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm()}
    try:
        if action in ("summary", "tags"):
            result = ai.summarize(note) if action == "summary" else ai.suggest_tags(note)
            # A slow API request must not overwrite a concurrent edit or recreate a deleted note.
            original = Note.objects.filter(pk=pk, title=note.title, body=note.body)
            if not original.update(**{action: result}):
                messages.warning(request, "The note changed. Please open it and try again.")
                return redirect("note_list")
            messages.success(request, "Summary saved." if action == "summary" else "Tags saved.")
            return redirect("note_detail", pk=pk)
        if action == "quiz":
            context["quiz"] = ai.quiz(note)
        elif action == "ask":
            form = context["form"] = QuestionForm(request.POST)
            if form.is_valid():
                context["answer"] = ai.ask_note(note, form.cleaned_data["question"])
    except ai.AIError as error:
        messages.error(request, str(error))
    return render(request, "notes/note_detail.html", context)


@require_http_methods(["GET", "POST"])
def ask_notes(request):
    form = QuestionForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    if form.is_valid():
        try:
            answer, sources = ai.ask_notes(form.cleaned_data["question"])
            context.update(answer=answer, sources=sources)
        except ai.AIError as error:
            messages.error(request, str(error))
    return render(request, "notes/ask_notes.html", context)
