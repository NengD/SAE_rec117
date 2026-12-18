# Fusionne les questions en double (même texte, sans tenir compte des majuscules ni des espaces).
# Avant, peuplement_reel.py créait une nouvelle Question pour chaque extrait : la même question
# posée à Rivkah et à Gontard existait deux fois, et la fiche d'un extrait ne proposait donc
# aucune bifurcation « posée à … » vers l'autre artiste.
# On garde la question la plus ancienne (le plus petit id) et on y rattache les extraits des doublons.

from django.db import migrations


def fusionner_questions(apps, schema_editor):
    Question = apps.get_model('rec117', 'Question')
    QuestionExtrait = apps.get_model('rec117', 'QuestionExtrait')

    gardees = {}  # texte normalisé -> question gardée
    for question in Question.objects.order_by('idQuestion'):
        cle = ' '.join(question.texteQuestion.split()).lower()
        gardee = gardees.setdefault(cle, question)
        if gardee.pk == question.pk:
            continue
        # Doublon : ses liens passent sur la question gardée
        for lien in QuestionExtrait.objects.filter(question=question):
            deja_lie = QuestionExtrait.objects.filter(extrait_id=lien.extrait_id, question=gardee).exists()
            if deja_lie:
                lien.delete()  # l'extrait avait déjà cette question : on ne la met pas deux fois
            else:
                lien.question = gardee
                lien.save(update_fields=['question'])
        question.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('rec117', '0007_merge_20261202_1716'),
    ]

    operations = [
        migrations.RunPython(fusionner_questions, migrations.RunPython.noop),
    ]
