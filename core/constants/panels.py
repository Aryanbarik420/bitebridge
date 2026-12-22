class Panel:
    CUSTOMER = "customer"
    VENDOR = "vendor"
    DELIVERY = "delivery"
    ADMIN = "admin"

    CHOICES = [
        (CUSTOMER, "Customer"),
        (VENDOR, "Vendor"),
        (DELIVERY, "Delivery Partner"),
        (ADMIN, "Admin"),
    ]

    SELF_REGISTER_CHOICES = [
        (CUSTOMER, "Customer"),
        (VENDOR, "Vendor"),
        (DELIVERY, "Delivery Partner"),
    ]
