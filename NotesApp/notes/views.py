from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import NoteForm
from .models import Note


@require_GET
def note_list(request):
    query = request.GET.get("q", "").strip()[:200]
    notes = Note.objects.order_by("-created_at", "-pk")
    if query:
        notes = notes.filter(Q(title__icontains=query) | Q(body__icontains=query))
    return render(request, "notes/note_list.html", {"notes": notes, "query": query})


@require_GET
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)
    return render(request, "notes/note_detail.html", {"note": note})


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
