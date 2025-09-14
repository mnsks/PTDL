from django.db import models
from django.contrib.auth.models import User
from apps.users.models import Team

class Evaluation(models.Model):
    evaluator = models.ForeignKey(User, related_name='given_evaluations', on_delete=models.CASCADE)
    evaluated_member = models.ForeignKey(User, related_name='received_evaluations', null=True, blank=True, on_delete=models.CASCADE)
    evaluated_team = models.ForeignKey(Team, related_name='team_evaluations', null=True, blank=True, on_delete=models.CASCADE)
    score = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)
    task = models.ForeignKey('Task', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        target = self.evaluated_member or self.evaluated_team
        return f"{self.evaluator} -> {target} : {self.score}"
