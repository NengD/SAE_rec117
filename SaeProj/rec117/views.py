from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Prefetch
from django.urls import reverse, reverse_lazy
from django.views.generic import TemplateView, UpdateView

from rec117.forms import InscriptionForm, ProfilUtilisateurForm
from rec117.models import (Artiste, ConfigurationSite, Extrait, GenreMusical, Interview,
                            Lieu, ProfilUtilisateur, Question, QuestionExtrait)

NB_CONTENUS_RECENTS_PAR_DEFAUT = 10


def _extraits_avec_relations():
    timecodes_lies = QuestionExtrait.objects.select_related(
        "extrait__interview__artiste",
        "extrait__interview__lieu",
    ).prefetch_related("extrait__interview__artiste__genres")
    timecodes = QuestionExtrait.objects.select_related("question").prefetch_related(
        Prefetch("question__timecodes", queryset=timecodes_lies),
    )
    return Extrait.objects.select_related(
        "interview__artiste",
        "interview__lieu",
    ).prefetch_related(
        "interview__artiste__genres",
        "questions",
        Prefetch("timecodes", queryset=timecodes),
    )


def _interviews_avec_relations():
    extraits = Extrait.objects.prefetch_related("timecodes__question")
    return Interview.objects.select_related("artiste", "lieu").prefetch_related(
        "artiste__genres",
        Prefetch("extraits", queryset=extraits),
    )


def _lecteur_prefere(user):
    if not user.is_authenticated:
        return "YOUTUBE"
    return (
        ProfilUtilisateur.objects.filter(user=user)
        .values_list("lecteurPrefere", flat=True)
        .first()
        or "YOUTUBE"
    )


class ConnexionUtilisateurView(LoginView):
    template_name = "rec117/administration/connexion_utilisateur.html"
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        return reverse("home")


class HomeView(TemplateView):
    template_name = "rec117/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["lecteur_prefere"] = _lecteur_prefere(self.request.user)

        # Données pour les filtres
        context['genres'] = GenreMusical.objects.all()
        context['lieux'] = Lieu.objects.all()
        context['artistes'] = Artiste.objects.all()

        # Données pour les carrousels et les fiches de la modale
        context['extraits'] = _extraits_avec_relations()
        context['interviews'] = _interviews_avec_relations().order_by('idInterview')
        nombre_videos = ConfigurationSite.objects.values_list('nombre_videos_carrousel', flat=True).first()
        nombre_videos = nombre_videos or NB_CONTENUS_RECENTS_PAR_DEFAUT
        context['derniers_extraits'] = _extraits_avec_relations().order_by(
            '-dateMiseEnLigne', '-idExtrait'
        )[:nombre_videos]
        context['dernieres_interviews'] = Interview.objects.order_by(
            '-dateMiseEnLigne', '-idInterview'
        )[:nombre_videos]

        # Interview à la une : la dernière ajoutée en base
        context['interview_a_la_une'] = Interview.objects.order_by('idInterview').last()

        return context


class MindMapView(TemplateView):
    template_name = "rec117/mindmap.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["lecteur_prefere"] = _lecteur_prefere(self.request.user)

        # Données pour les branches de la carte
        context['artistes'] = Artiste.objects.prefetch_related("genres", "interviews")
        context['questions'] = Question.objects.prefetch_related("extraits")
        context['genres'] = GenreMusical.objects.prefetch_related("artistes")
        context['lieux'] = Lieu.objects.prefetch_related("interviews")

        # Données pour les fiches de la modale
        context['interviews'] = _interviews_avec_relations().order_by('idInterview')
        context['extraits'] = _extraits_avec_relations()

        return context


class ProfilUtilisateurView(LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, UpdateView):
    template_name = "rec117/profil.html"
    model = ProfilUtilisateur
    form_class = ProfilUtilisateurForm
    success_url = reverse_lazy("profil")
    success_message = "Votre lecteur vidéo préféré a été enregistré."
    login_url = "connexion"

    def get_object(self, queryset=None):
        profil, _ = ProfilUtilisateur.objects.get_or_create(user=self.request.user)
        return profil

    def test_func(self):
        return not self.request.user.is_staff


def inscription(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = InscriptionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        utilisateur = form.save()
        login(request, utilisateur)
        return redirect('home')

    return render(request, 'rec117/administration/inscription.html', {'form': form})