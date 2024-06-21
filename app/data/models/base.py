import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from app.data.managers.common import BaseManager


class Identifiable(models.Model):
    """An abstract base class model that provides a universally unique identifier (UUID) for each
    instance of any model that inherits from it.

    It features an `id` field that serves as the primary key, and an additional `identifier` field
    for external references or additional identification needs. `ocurred_at` tracks the occurrence
    of a specific event
    """

    id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        primary_key=True,
    )
    identifier = models.UUIDField(editable=False, unique=True, default=uuid.uuid4)
    occurred_at = models.DateTimeField(
        _(
            "occurred at",
        ),
    )

    class Meta:
        abstract = True


class Auditable(models.Model):
    """An abstract base class model that provides audit fields for tracking entity creation,
    updates and the occurrence of a specific event.

    Fields:
        created_at(DateTime): Timestamp of when an entity was created
        updated_at(DateTime): Timestamp of when an entity was updated
        created_by(UUID): The user who created the entity
        updated_by(UUID): The user who updated the entity
    """

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)
    created_by = models.UUIDField(_("created by"))
    updated_by = models.UUIDField(_("updated by"))

    class Meta:
        abstract = True


class Deletable(models.Model):
    """An abstract base class model that adds a `deleted` field to any inheriting model, allowing
    for soft deletion.

    Instead of records being removed from the database, the `deleted` field is used
    to mark entities as deleted. This approach preserves the deleted entities for audit or other
    purposes while effectively hiding them from normal application operations.
    """

    deleted = models.BooleanField(_("deleted"), default=False)

    class Meta:
        abstract = True


class Archivable(models.Model):
    """An abstract base class model that adds a `active` field to any inheriting model, allowing
    for archiving.

    Instead of records being removed from the database, the `active` field is used
    to mark entities as active. This approach preserves the active entities for audit or other
    purposes while effectively hiding them from normal application operations.
    """

    active = models.BooleanField(_("active"), default=True)

    class Meta:
        abstract = True


class BaseModel(Identifiable, Auditable, Deletable, Archivable):
    """A foundational model that incorporates common functionality needed across various models.

    It inherits from Identifiable, Auditable, Deletable, and Archivable to provide a
    comprehensive set of features, including unique identification, audit trails, soft deletion,
    and archiving capabilities.

    Additionally, it includes a 'system_generated' field to flag entries that were
    created by automated processes rather than through direct user actions.

    The BaseManager is the default manager for this model, offering enhanced query capabilities
    that respect the soft deletion and archiving behaviors defined by Deletable and Archivable.

    This model is abstract and intended to be extended by other models that require this common
    functionality.
    """

    system_generated = models.BooleanField(_("system generated"), default=False)

    objects = BaseManager()

    class Meta(Identifiable.Meta, Auditable.Meta, Deletable.Meta, Archivable.Meta):
        abstract = True


class AbstractBase(BaseModel):
    """An abstract base model that extends BaseModel, adding a relationship to the User model.

    This model serves as a further foundational layer for other models that specifically
    require an association with a user.

    The 'user' field is a ForeignKey linking to the User model, allowing for the tracking of
    which user is associated with instances of models extending AbstractBase.

    This model is intended to be used as a base for creating other models that need to incorporate
    user association on top of the features provided by BaseModel, such as unique identifiers,
    audit trails, soft deletion, and archiving capabilities.

    Instances of models extending AbstractBase are protected on user deletion, as indicated by the
    on_delete=models.PROTECT behavior, ensuring that data integrity is maintained.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        related_name="%(class)s_set",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    class Meta(BaseModel.Meta):
        abstract = True
