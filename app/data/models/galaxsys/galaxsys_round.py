from django.db import models


class GalaxsysRound(models.Model):
    """
    Holds information about a galaxsys round
    a whole round can be reverted, after which we shouldn't accept
    more bets/wins for that round
    """
    round_id = models.CharField(max_length=255, unique=True)
    is_reverted = models.BooleanField(default=False)

    def __str__(self):
        return self.round_id
