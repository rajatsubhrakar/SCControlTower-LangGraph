ROLE_PERMISSIONS = {
    "store_associate": {
        "can_create_order": False,
        "can_view_draft_policy": False
    },
    "store_manager": {
        "can_create_order": True,
        "can_view_draft_policy": False
    },
    "compliance_analyst": {
        "can_create_order": False,
        "can_view_draft_policy": True
    },
    "legal_counsel": {
        "can_create_order": False,
        "can_view_draft_policy": True
    }
}


def can_create_order(user_role: str) -> bool:
    role = ROLE_PERMISSIONS.get(user_role)
    return bool(role and role["can_create_order"])


def can_view_policy(user_role: str, approval_status: str) -> bool:
    role = ROLE_PERMISSIONS.get(user_role)

    if not role:
        return False

    if approval_status == "APPROVED":
        return True

    return role["can_view_draft_policy"]
