{
    "name": "Lawyer Case Management - Invoicing",
    "summary": "Invoice case fees and track paid amounts from real customer payments",
    "description": "Bridge between Lawyer Case Management and Invoicing.",
    "version": "18.0.1.0.0",
    "category": "Services/Legal",
    "author": "Mohamed Shaban",
    "website": "https://github.com/mo-shaban/Lawyer-Management",
    "license": "LGPL-3",
    "depends": ["lawyer_case_management", "account"],
    "data": [
        "views/law_case_views.xml",
        "views/account_move_views.xml",
    ],
    "images": ["static/description/banner.png"],
    "pre_init_hook": "pre_init_hook",
    "installable": True,
    "auto_install": True,
}
