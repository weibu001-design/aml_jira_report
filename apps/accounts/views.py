from django.contrib.auth import get_user_model, login
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render

from .forms import InitialAdminForm


@transaction.atomic
def initial_setup(request):
    user_model = get_user_model()
    if user_model.objects.select_for_update().exists():
        raise Http404("系统已经完成初始化。")

    form = InitialAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.is_staff = True
        user.is_superuser = True
        user.save()
        login(request, user)
        return redirect("projects:create")
    return render(request, "accounts/initial_setup.html", {"form": form})
