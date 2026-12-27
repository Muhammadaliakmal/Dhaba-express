"""API dependencies."""

from typing import Annotated
from fastapi import Depends

from dhaba.backend.core.database import DbSession
from dhaba.backend.core.security import (
    get_current_user,
    require_customer,
    require_admin,
    require_kitchen_staff,
    require_staff,
)
from dhaba.backend.models.user import User

# Re-export for convenience
CurrentUser = Annotated[User, Depends(get_current_user)]
CustomerUser = Annotated[User, Depends(require_customer)]
AdminUser = Annotated[User, Depends(require_admin)]
KitchenUser = Annotated[User, Depends(require_kitchen_staff)]
StaffUser = Annotated[User, Depends(require_staff)]
DbDep = DbSession
