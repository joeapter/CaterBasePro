from decimal import Decimal
import math
import secrets
from datetime import time, timedelta

from django.db import models
from django.utils import timezone
from django.conf import settings
from django.urls import reverse
from django.utils.text import slugify

# Default footer text appended to every estimate prior to signatures.
DEFAULT_CONTRACT_TERMS = (
    "By approving this estimate you confirm the event details listed above and "
    "agree to remit the deposit listed in the summary to reserve the date. The "
    "remaining balance is due five (5) days before the event unless otherwise "
    "noted in writing. Any changes to guest counts, rentals, or services must be "
    "confirmed in writing. The client is responsible for venue access, utilities, "
    "and permits. Payment signifies acceptance of these terms."
)

DEFAULT_PAYMENT_TERMS = (
    "30% deposit due upon acceptance to reserve date. Remaining balance due on "
    "the event date unless alternate arrangements are approved in writing."
)

PAYMENT_METHOD_CHOICES = [
    ("BANK_TRANSFER", "Bank transfer"),
    ("CASH", "Cash"),
    ("CREDIT_CARD", "Credit card"),
    ("CHECK", "Check"),
]

STAFF_ROLE_CHOICES = [
    ("KITCHEN", "Kitchen Staff"),
    ("WAIT", "Wait Staff"),
    ("MANAGEMENT", "Management Staff"),
]

SHOPPING_CATEGORY_CHOICES = [
    ("PRODUCE", "Produce"),
    ("MEAT_POULTRY_FISH", "Meat / Poultry / Fish"),
    ("DAIRY_EGGS", "Dairy / Eggs"),
    ("PANTRY", "Pantry"),
    ("BAKERY", "Bakery"),
    ("FROZEN", "Frozen"),
    ("BEVERAGES", "Beverages"),
    ("DISPOSABLES", "Disposables"),
    ("OTHER", "Other"),
]

PLANNER_SECTION_CHOICES = [
    ("DECOR", "Decor"),
    ("RENTALS", "Rentals"),
    ("ORDERS", "Orders"),
    ("SPECIAL_REQUESTS", "Special Requests"),
    ("PRINTING", "Printing"),
    ("STAFFING", "Staffing"),
]

PLANNER_ICON_KEY_CHOICES = [
    ("circle", "Circle (placeholder)"),
    ("palette", "Palette"),
    ("armchair", "Armchair"),
    ("clipboard", "Clipboard"),
    ("printer", "Printer"),
    ("users", "Users"),
    ("file", "File"),
    ("sparkles", "Sparkles"),
    ("table", "Table"),
    ("package", "Package"),
]

DOCUMENT_BACKGROUND_CHOICES = [
    ("CLEAN", "Clean white"),
    ("WATERCOLOR_SAGE", "Watercolor sage wash"),
    ("WATERCOLOR_ROSE", "Blush watercolor wash"),
    ("TEXTURED_STONE", "Textured stone wash"),
    ("STENCIL_EUCALYPTUS", "Eucalyptus stencil (greens)"),
    ("STENCIL_BLUSH", "Blush bloom stencil"),
    ("STENCIL_MARBLE", "Marble stencil"),
    ("STENCIL_BOTANICAL", "Botanical parchment stencil"),
    ("STENCIL_WOODLAND", "Rustic board stencil"),
]

DOCUMENT_FONT_CHOICES = [
    ("SERIF", "Classic serif"),
    ("SANS", "Modern sans"),
]

DOCUMENT_SURFACE_CHOICES = [
    ("CARD", "Elevated white cards"),
    ("TRANSPARENT", "Transparent over background"),
]

MENU_TYPE_CHOICES = [
    ("STANDARD", "Standard"),
    ("KIDDUSH", "Kiddush"),
]


class CatererAccount(models.Model):
    """
    Tenant model – one per catering business / brand.
    """
    CURRENCY_CHOICES = [
        ("ILS", "Israeli Shekel"),
        ("USD", "US Dollar"),
        ("EUR", "Euro"),
        ("GBP", "British Pound"),
    ]

    name = models.CharField(max_length=200)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="caterer_accounts",
        help_text="The Django user who owns this catering business.",
    )

    default_currency = models.CharField(
        max_length=3,
        choices=CURRENCY_CHOICES,
        default="ILS",
    )

    # Pricing defaults
    default_food_markup = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("3.00")
    )
    staff_hourly_rate = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal("50.00")
    )
    staff_tip_per_waiter = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal("80.00")
    )

    real_dishes_price_per_person = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal("16.00")
    )
    real_dishes_flat_fee = models.DecimalField(
        "Delivery fee",
        max_digits=8,
        decimal_places=2,
        default=Decimal("400.00"),
        help_text="Flat delivery / dishes fee applied once when real dishes are requested.",
    )

    primary_contact_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Name used for greetings and dashboard personalization.",
    )
    company_phone = models.CharField(max_length=50, blank=True)
    company_email = models.EmailField(blank=True)
    company_address = models.TextField(blank=True)
    bank_details = models.TextField(
        blank=True,
        help_text="Wire / bank instructions that appear on estimates and invoices.",
    )
    brand_logo = models.FileField(upload_to="caterer_logos/", null=True, blank=True)
    schedule_segment_defaults = models.JSONField(
        default=dict,
        blank=True,
        help_text="Default minutes per event schedule segment, keyed by segment name.",
    )
    brand_primary_color = models.CharField(
        max_length=7,
        default="#0f172a",
        help_text="Primary accent color for PDF headings.",
    )
    brand_accent_color = models.CharField(
        max_length=7,
        default="#b08c6d",
        help_text="Accent color used for highlights and cards.",
    )
    document_background = models.CharField(
        max_length=30,
        choices=DOCUMENT_BACKGROUND_CHOICES,
        default="CLEAN",
    )
    document_font_family = models.CharField(
        max_length=20,
        choices=DOCUMENT_FONT_CHOICES,
        default="SANS",
    )
    document_surface_style = models.CharField(
        max_length=20,
        choices=DOCUMENT_SURFACE_CHOICES,
        default="CARD",
        help_text="Control whether PDFs use floating cards or transparent sections.",
    )
    default_payment_terms = models.TextField(
        blank=True,
        default=DEFAULT_PAYMENT_TERMS,
        help_text="Shown on new estimates unless overridden.",
    )
    estimate_number_counter = models.PositiveIntegerField(
        default=1000,
        help_text="Next estimate/invoice number to issue.",
    )
    dashboard_banner_message = models.TextField(
        blank=True,
        help_text="Message shown on the dashboard. Leave blank when you have nothing to announce.",
    )
    dashboard_banner_start = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Optional start datetime for the dashboard message.",
    )
    dashboard_banner_end = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Optional end datetime for the dashboard message.",
    )
    trial_started_at = models.DateTimeField(null=True, blank=True)
    trial_expires_at = models.DateTimeField(null=True, blank=True)
    slug = models.SlugField(
        unique=True,
        blank=True,
        null=True,
        help_text="Used for public inquiry links. Example: palatecatering",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Company profile"
        verbose_name_plural = "Company profiles"

    def __str__(self):
        return self.name

    def get_brand_font_stack(self):
        if self.document_font_family == "SERIF":
            return '"Georgia", "Times New Roman", serif'
        return '"Helvetica Neue", Arial, "Segoe UI", sans-serif'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "caterer"
            slug_candidate = base_slug
            counter = 1
            while CatererAccount.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        now = timezone.now()
        if not self.trial_started_at:
            self.trial_started_at = now
        if not self.trial_expires_at and self.trial_started_at:
            self.trial_expires_at = self.trial_started_at + timedelta(days=30)
        super().save(*args, **kwargs)


class MenuCategory(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="menu_categories"
    )
    name = models.CharField(max_length=100)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "Menu categories"

    def __str__(self):
        return f"{self.caterer.name} – {self.name}"


class MenuItem(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="menu_items"
    )
    category = models.ForeignKey(
        MenuCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
    )

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    sort_order_override = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Optional. Lower numbers appear before alphabetized items.",
    )

    # Internal cost per serving (one person)
    cost_per_serving = models.DecimalField(max_digits=8, decimal_places=2)
    menu_type = models.CharField(
        max_length=20,
        choices=MENU_TYPE_CHOICES,
        default="STANDARD",
    )

    # Markup (e.g. 3.00 for cost x3)
    markup = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("3.00")
    )

    # For items where you serve half a portion, etc.
    default_servings_per_person = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("1.00")
    )

    is_active = models.BooleanField(default=True)
    awaiting_price = models.BooleanField(
        "Awaiting price",
        default=False,
        help_text=(
            "Package-only item with no price yet. Hidden from the regular estimate menu "
            "(it can still be used in preset menus). Cleared automatically once a cost is entered."
        ),
    )

    wait_staff_instructions = models.TextField(
        blank=True,
        help_text="Instructions printed on the Wait Staff Workflow sheet.",
    )

    def price_per_serving(self) -> Decimal:
        return (self.cost_per_serving * self.markup).quantize(Decimal("0.01"))

    def save(self, *args, **kwargs):
        # Once a price is entered the item is ready for the regular menu.
        if self.awaiting_price and (self.cost_per_serving or Decimal("0.00")) > 0:
            self.awaiting_price = False
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"awaiting_price"}
        super().save(*args, **kwargs)

    @staticmethod
    def offerable_for(estimate=None):
        """
        Q filter for items that may be offered on an estimate's menu picker:
        everything except items awaiting a price, unless that estimate already
        uses them (e.g. through a preset menu), so saving it doesn't drop them.
        """
        q = models.Q(awaiting_price=False)
        if estimate is not None and estimate.pk:
            q |= models.Q(
                id__in=EstimateFoodChoice.objects.filter(estimate=estimate).values("menu_item_id")
            )
        return q

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class AwaitingPriceMenuItem(MenuItem):
    """Admin view of package-only menu items that still need a price."""

    class Meta:
        proxy = True
        verbose_name = "Menu item awaiting price"
        verbose_name_plural = "Menu items awaiting prices"


class MenuTemplate(models.Model):
    """
    A named selection of menu items for quick reuse (e.g. 'Bar Mitzvah Buffet').
    """
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="templates",
    )
    name = models.CharField(max_length=200)
    items = models.ManyToManyField(MenuItem, related_name="templates")
    menu_type = models.CharField(
        max_length=20,
        choices=MENU_TYPE_CHOICES,
        default="STANDARD",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("caterer", "name", "menu_type")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class PresetMenu(models.Model):
    """
    A prix-fixe / choice menu: a fixed price-per-person menu built from curated
    categories the customer picks from (e.g. "Appetizer – choose 3"). Premium
    options can carry a per-person surcharge. Can be printed for the customer or
    poured into a regular estimate.
    """
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="preset_menus"
    )
    name = models.CharField(max_length=200)
    description = models.TextField(
        blank=True,
        help_text="Optional intro text shown at the top of the customer menu.",
    )
    price_per_person = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Fixed base price per guest. Premium item surcharges are added on top of this.",
    )
    menu_type = models.CharField(
        max_length=20,
        choices=MENU_TYPE_CHOICES,
        default="STANDARD",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Preset menu"
        verbose_name_plural = "Preset menus"

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"

    def surcharge_map(self):
        """
        Returns {menu_item_id: surcharge_per_person} for every premium option in
        this preset (items whose surcharge is greater than zero).
        """
        result = {}
        for cat in self.categories.all():
            for pmi in cat.items.all():
                surcharge = pmi.surcharge_per_person or Decimal("0.00")
                if surcharge > 0:
                    # Keep the highest surcharge if the same item appears twice.
                    result[pmi.menu_item_id] = max(result.get(pmi.menu_item_id, Decimal("0.00")), surcharge)
        return result

    def all_menu_item_ids(self):
        ids = []
        for cat in self.categories.all():
            for pmi in cat.items.all():
                if pmi.menu_item_id not in ids:
                    ids.append(pmi.menu_item_id)
        return ids

    def base_cost_per_person(self):
        """
        Informational: what one of each included (non-surcharge) option would cost
        per guest at menu prices. Helps decide the fixed price while building.
        """
        total = Decimal("0.00")
        for cat in self.categories.all():
            for pmi in cat.items.all():
                mi = pmi.menu_item
                servings = mi.default_servings_per_person or Decimal("1.00")
                total += (mi.cost_per_serving * servings * mi.markup)
        return total.quantize(Decimal("0.01"))


class PresetMenuCategory(models.Model):
    """
    A course / section inside a preset menu, carrying a selection rule
    (e.g. "Appetizer – Choose 3", "Soup – Pick one or none").
    """
    preset_menu = models.ForeignKey(
        PresetMenu, on_delete=models.CASCADE, related_name="categories"
    )
    name = models.CharField(max_length=120)
    selection_label = models.CharField(
        max_length=120,
        blank=True,
        help_text="Printed instruction, e.g. 'Choose 3' or 'Pick one (or none)'. "
        "Auto-derived from the pick counts if left blank.",
    )
    min_choices = models.PositiveIntegerField(
        default=0,
        help_text="Fewest options the customer must pick (0 = optional).",
    )
    max_choices = models.PositiveIntegerField(
        default=1,
        help_text="Most options the customer may pick.",
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Preset menu category"
        verbose_name_plural = "Preset menu categories"

    def __str__(self):
        return f"{self.name} – {self.preset_menu.name}"

    def choice_label(self):
        if (self.selection_label or "").strip():
            return self.selection_label.strip()
        lo = self.min_choices or 0
        hi = self.max_choices or 0
        if hi <= 0:
            return ""
        if lo == hi:
            return f"Choose {hi}"
        if lo == 0:
            return f"Choose up to {hi}"
        return f"Choose {lo}–{hi}"


class PresetMenuItem(models.Model):
    """
    One option inside a preset category, pointing at an existing MenuItem and
    optionally carrying a per-person surcharge for premium picks.
    """
    # Denormalized link to the parent menu so options can be edited directly on
    # the PresetMenu page (kept in sync with category.preset_menu on save).
    preset_menu = models.ForeignKey(
        PresetMenu,
        on_delete=models.CASCADE,
        related_name="options",
        null=True,
        blank=True,
    )
    category = models.ForeignKey(
        PresetMenuCategory, on_delete=models.CASCADE, related_name="items"
    )
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE, related_name="preset_uses"
    )
    surcharge_per_person = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Extra charge per guest when this premium option is chosen. Leave 0 for included items.",
    )
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Preset menu item"
        verbose_name_plural = "Preset menu items"

    def __str__(self):
        return f"{self.menu_item.name} in {self.category.name}"

    def item_price_per_person(self):
        mi = self.menu_item
        servings = mi.default_servings_per_person or Decimal("1.00")
        return (mi.cost_per_serving * servings * mi.markup).quantize(Decimal("0.01"))

    def save(self, *args, **kwargs):
        # Keep the denormalized preset_menu consistent with the chosen category.
        if self.category_id:
            self.preset_menu_id = self.category.preset_menu_id
        super().save(*args, **kwargs)


class ExtraItem(models.Model):
    """
    Decor / rental / add-on items (popcorn machine, projector, etc).
    """
    CATEGORY_CHOICES = [
        ("DECOR", "Decor"),
        ("RENTAL", "Rental"),
        ("SERVICE", "Service"),
        ("OTHER", "Other"),
    ]

    CHARGE_TYPE_CHOICES = [
        ("PER_EVENT", "Per event"),
        ("PER_PERSON", "Per person"),
    ]

    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="extra_items"
    )
    name = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="RENTAL"
    )
    charge_type = models.CharField(
        max_length=20, choices=CHARGE_TYPE_CHOICES, default="PER_EVENT"
    )

    cost = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Internal cost",
    )
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        help_text="Customer price (per person or per event, depending on charge type)",
    )

    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class TableclothOption(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="tablecloth_options"
    )
    name = models.CharField(max_length=200)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("caterer", "name")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class PlasticwareOption(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="plasticware_options"
    )
    name = models.CharField(max_length=200)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("caterer", "name")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class Estimate(models.Model):
    """
    One estimate / quote for a customer event.
    """
    CURRENCY_CHOICES = CatererAccount.CURRENCY_CHOICES

    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="estimates"
    )

    # Customer & event info
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=50, blank=True)
    customer_email = models.EmailField(blank=True)

    event_type = models.CharField(max_length=100, blank=True)
    event_date = models.DateField(default=timezone.now)
    event_location = models.CharField(max_length=255, blank=True)
    guest_count = models.PositiveIntegerField(default=0)
    guest_count_kids = models.PositiveIntegerField(
        default=0,
        help_text="Kids count for separate pricing when using kids menu category.",
    )
    kids_discount_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("25.00"),
        help_text="Discount applied to kids when no kids menu is used (e.g., kids eat adult menu at a reduced rate).",
    )

    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default="ILS"
    )
    estimate_type = models.CharField(
        max_length=20,
        choices=MENU_TYPE_CHOICES,
        default="STANDARD",
    )
    preset_menu = models.ForeignKey(
        "PresetMenu",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="estimates",
        help_text="If set, this estimate was built from a preset / choice menu.",
    )

    # Included disposables
    include_premium_plastic = models.BooleanField(default=True)
    include_premium_tablecloths = models.BooleanField(default=True)
    tablecloth_details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional per-meal tablecloth notes and charges.",
    )
    plasticware_color = models.CharField(
        max_length=200,
        blank=True,
        help_text="Chad Paami color choice when using disposables.",
    )

    # Real dishes option
    wants_real_dishes = models.BooleanField(default=False)
    real_dishes_price_per_person = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    real_dishes_flat_fee = models.DecimalField(
        "Delivery fee",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=(
            "Flat delivery / dishes fee applied once when real dishes are requested. "
            "Enter 0 to remove the fee for this estimate; leave blank to use the caterer default."
        ),
    )

    # Staff
    staff_hours = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("6.00")
    )
    extra_waiters = models.PositiveIntegerField(default=0)
    staff_count_override = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Optional: override the total staff count and ignore automatic calculation.",
    )
    staff_hourly_rate = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    staff_tip_per_waiter = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    client_tipped_at_event = models.BooleanField(
        default=False,
        help_text="Exclude suggested waiter tip from totals when client tips directly at the event.",
    )

    meal_plan = models.JSONField(
        default=list,
        blank=True,
        help_text="List of meal names (e.g. Friday Dinner, Shabbos Lunch) used to organize menu selections.",
    )
    meal_service_details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional per-meal overrides for staffing and dish rentals.",
    )
    meal_guest_overrides = models.JSONField(
        default=dict,
        blank=True,
        help_text="Optional override per meal for adult/kid counts.",
    )
    estimate_number = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Sequential estimate/invoice number for client-facing docs.",
    )
    exchange_rate = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("1.00"),
        help_text="Optional manual FX rate to convert totals into the selected currency.",
    )

    # Stored totals (we can recalc in save())
    food_price_per_person = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    extras_total = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    staff_total = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    dishes_total = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    grand_total = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    discount_label = models.CharField(
        "Discount label",
        max_length=120,
        blank=True,
        help_text="Optional label shown next to the discount on the PDF (e.g. 'Loyalty discount').",
    )
    discount_amount = models.DecimalField(
        "Discount",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Amount taken off the grand total. Leave at 0 to keep the discount off the PDF.",
    )
    subtotal_before_discount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    discount_applied = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    include_vat = models.BooleanField(
        "Add VAT",
        default=False,
        help_text="Adds VAT to the total and shows the VAT line on the printed totals page.",
    )
    vat_percentage = models.DecimalField(
        "VAT %",
        max_digits=5,
        decimal_places=2,
        default=Decimal("18.00"),
        help_text="VAT rate applied to the total after any discount.",
    )
    vat_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    deposit_amount = models.DecimalField(
        "Deposit due",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    deposit_received = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Amount actually received toward this estimate/invoice.",
    )
    balance_due = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    manual_meal_totals = models.JSONField(
        blank=True,
        default=dict,
        help_text="Stores manual per-meal price overrides.",
    )

    notes_internal = models.TextField(blank=True)
    notes_for_customer = models.TextField(blank=True)
    payment_instructions = models.TextField(
        blank=True,
        help_text="Shown on invoices and PDF downloads so clients know how to pay.",
    )
    payment_terms = models.TextField(
        blank=True,
        help_text="High-level schedule (e.g. deposit %, final due date).",
    )
    deposit_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("30.00"),
        help_text="Used to calculate deposit in the PDF summary.",
    )
    show_expected_deposit = models.BooleanField(
        "Show expected deposit",
        default=True,
        help_text="Shows the expected deposit line on the printed totals page.",
    )
    payment_method = models.CharField(
        max_length=30,
        blank=True,
        choices=PAYMENT_METHOD_CHOICES,
        help_text="Primary payment method for this document.",
    )
    is_invoice = models.BooleanField(
        default=False,
        help_text="Set automatically when the quote is converted into an invoice.",
    )
    contract_terms = models.TextField(
        blank=True,
        default=DEFAULT_CONTRACT_TERMS,
        help_text="Terms + conditions shown at the bottom of the summary/PDF.",
    )
    terms_acknowledged = models.BooleanField(
        default=False,
        help_text="Check when the client has acknowledged the contract terms.",
    )
    signature_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Name of the person signing/approving the estimate.",
    )
    signature_title = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional title to show under the signature line.",
    )
    signature_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date the estimate or invoice was accepted.",
    )
    is_ala_carte = models.BooleanField(
        default=False,
        help_text="Skip staff/dishes/plastic info – food delivery only (a la carte).",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("caterer", "estimate_number")

    def __str__(self):
        return f"{self.customer_name} – {self.event_type} ({self.event_date})"

    # ---- Helpers ----

    def _get_staff_hourly_rate(self) -> Decimal:
        return (
            self.staff_hourly_rate
            or self.caterer.staff_hourly_rate
            or Decimal("0.00")
        )

    def _get_staff_tip_per_waiter(self) -> Decimal:
        return (
            self.staff_tip_per_waiter
            or self.caterer.staff_tip_per_waiter
            or Decimal("0.00")
        )

    def base_waiter_count(self) -> int:
        guests = self.guest_count or 0
        if guests == 0:
            return 0
        if guests <= 50:
            return 2
        elif guests <= 75:
            return 3
        elif guests <= 100:
            return 4
        extra = max(guests - 100, 0)
        return 4 + math.ceil(extra / 25)

    def total_waiter_count(self) -> int:
        if self.staff_count_override is not None:
            return int(self.staff_count_override)
        return self.base_waiter_count() + (self.extra_waiters or 0)

    @staticmethod
    def _clean_decimal(value, default=None):
        """
        Safely coerce incoming JSON/POST values into a Decimal, falling back when invalid.
        """
        if value in (None, ""):
            return default
        try:
            num = Decimal(str(value))
        except Exception:
            return default
        if num < 0:
            return default
        return num.quantize(Decimal("0.01"))

    @staticmethod
    def _clean_int(value, default=None):
        """
        Safely coerce incoming JSON/POST values into a non-negative integer.
        """
        if value in (None, ""):
            return default
        try:
            num = Decimal(str(value))
        except Exception:
            return default
        if num < 0:
            return default
        whole = num.to_integral_value()
        if num != whole:
            return default
        return int(whole)

    def _normalize_meal_plan(self):
        plan = [name.strip() for name in (self.meal_plan or []) if name and name.strip()]
        if not plan:
            plan = ["Signature Menu"]
        return plan

    def default_meal_name(self):
        return self._normalize_meal_plan()[0]

    def get_meal_plan(self):
        return self._normalize_meal_plan()

    def _prune_stale_manual_meal_totals(self):
        """
        Drop manual per-guest prices for meals that are no longer on the meal plan
        (e.g. a renamed/removed "Signature Menu"), so they don't linger as phantom meals.
        """
        totals = self.manual_meal_totals
        if not isinstance(totals, dict) or not totals:
            return
        plan_keys = {name.strip().lower() for name in self.get_meal_plan()}
        self.manual_meal_totals = {
            meal: value
            for meal, value in totals.items()
            if str(meal or "").strip().lower() in plan_keys
        }

    def meal_guest_counts(self):
        """
        Returns a mapping of meal name -> {"adults": Decimal, "kids": Decimal}
        respecting any per-meal guest overrides.
        """
        plan = self.get_meal_plan()
        overrides = self.meal_guest_overrides or {}
        default_adults = Decimal(self.guest_count or 0)
        default_kids = Decimal(self.guest_count_kids or 0)

        def _override_decimal(val, default_value):
            try:
                num = Decimal(str(val))
            except Exception:
                return default_value
            if num < 0:
                return default_value
            return num

        counts = {}
        for meal_name in plan:
            counts_override = overrides.get(meal_name) or {}
            counts[meal_name] = {
                "adults": _override_decimal(counts_override.get("adults"), default_adults),
                "kids": _override_decimal(counts_override.get("kids"), default_kids),
            }
        return counts

    def per_meal_service_summary(self, apply_exchange: bool = True):
        """
        Build per-meal staffing/dishes breakdown for templates and calculations.
        Only returns rows for meals that have explicit overrides saved.
        """
        if not self.meal_service_details:
            return []
        plan = self.get_meal_plan()
        detail_map = self.meal_service_details or {}
        guest_counts = self.meal_guest_counts()
        default_waiters = self.total_waiter_count()
        hourly_rate = self._get_staff_hourly_rate()
        base_tip = self._get_staff_tip_per_waiter()
        fx_rate = (self.exchange_rate or Decimal("1.00")) if apply_exchange else Decimal("1.00")
        base_dish_price = self.resolved_real_dishes_price_per_person()

        rows = []
        for meal_name in plan:
            raw = detail_map.get(meal_name)
            if not raw:
                continue
            wants_dishes = bool(raw.get("wants_real_dishes"))
            dish_price = self._clean_decimal(raw.get("real_dishes_price_per_person"), base_dish_price)
            if not wants_dishes:
                dish_price = Decimal("0.00")
            staff_hours = self._clean_decimal(raw.get("staff_hours"), Decimal("0.00"))
            tip_per_waiter = self._clean_decimal(raw.get("staff_tip_per_waiter"), base_tip)
            wait_staff_count = self._clean_int(raw.get("wait_staff_count"), default_waiters)
            if wait_staff_count is None:
                wait_staff_count = default_waiters
            guests = guest_counts.get(meal_name, {}).get("adults", Decimal("0.00"))

            dish_total = Decimal("0.00")
            if wants_dishes:
                dish_total = (dish_price or Decimal("0.00")) * guests

            labor_total = Decimal("0.00")
            tip_total = Decimal("0.00")
            if wait_staff_count:
                labor_total = (
                    hourly_rate * (staff_hours or Decimal("0.00")) * wait_staff_count
                )
                if not self.client_tipped_at_event:
                    tip_total = (tip_per_waiter or Decimal("0.00")) * wait_staff_count

            if fx_rate != Decimal("1.00"):
                if wants_dishes:
                    dish_price = (dish_price or Decimal("0.00")) * fx_rate
                    dish_total = dish_total * fx_rate
                labor_total = labor_total * fx_rate
                tip_total = tip_total * fx_rate
                if tip_per_waiter is not None:
                    tip_per_waiter = tip_per_waiter * fx_rate

            rows.append(
                {
                    "meal": meal_name,
                    "wants_real_dishes": wants_dishes,
                    "real_dishes_price_per_person": (dish_price or Decimal("0.00")).quantize(Decimal("0.01")),
                    "dishes_total": dish_total.quantize(Decimal("0.01")),
                    "staff_hours": (staff_hours or Decimal("0.00")).quantize(Decimal("0.01")),
                    "wait_staff_count": wait_staff_count,
                    "staff_tip_per_waiter": (
                        Decimal("0.00")
                        if self.client_tipped_at_event
                        else (tip_per_waiter or Decimal("0.00"))
                    ).quantize(Decimal("0.01")),
                    "staff_pay_total": labor_total.quantize(Decimal("0.01")),
                    "staff_tip_total": tip_total.quantize(Decimal("0.01")),
                    "guest_count": guests,
                }
            )

        return rows

    def calc_food_price_per_person(self) -> Decimal:
        total = Decimal("0.00")
        for section in self.meal_sections():
            total += section["price_per_guest"]
        return total.quantize(Decimal("0.01"))

    def calc_extras_total(self) -> Decimal:
        total = Decimal("0.00")
        for line in self.extra_lines.select_related("extra_item"):
            if line.override_price is not None:
                total += line.override_price
            else:
                item = line.extra_item
                qty = line.quantity or Decimal("1.0")
                if item.charge_type == "PER_PERSON":
                    total += item.price * Decimal(self.guest_count or 0) * qty
                else:
                    total += item.price * qty
        total += self.calc_tablecloth_total()
        return total.quantize(Decimal("0.01"))

    def calc_staff_total(self) -> Decimal:
        if self.is_ala_carte:
            return Decimal("0.00")
        if self.meal_service_details:
            rows = self.per_meal_service_summary(apply_exchange=False)
            if rows:
                total = sum(
                    (row["staff_pay_total"] + row["staff_tip_total"]) for row in rows
                )
                return total.quantize(Decimal("0.01"))
        waiters = self.total_waiter_count()
        if waiters == 0:
            return Decimal("0.00")
        hours = self.staff_hours or Decimal("0.00")
        rate = self._get_staff_hourly_rate()
        tip = self._get_staff_tip_per_waiter()
        staff_pay = rate * hours * waiters
        staff_tip = Decimal("0.00") if self.client_tipped_at_event else tip * waiters
        return (staff_pay + staff_tip).quantize(Decimal("0.01"))

    def resolved_real_dishes_flat_fee(self) -> Decimal:
        """Per-estimate fee wins whenever it is set — including an explicit 0.00.
        Only a blank field falls back to the caterer default."""
        if self.real_dishes_flat_fee is not None:
            return self.real_dishes_flat_fee
        if self.caterer_id:
            return self.caterer.real_dishes_flat_fee or Decimal("0.00")
        return Decimal("0.00")

    def resolved_real_dishes_price_per_person(self) -> Decimal:
        """Same blank-vs-zero rule as resolved_real_dishes_flat_fee()."""
        if self.real_dishes_price_per_person is not None:
            return self.real_dishes_price_per_person
        if self.caterer_id:
            return self.caterer.real_dishes_price_per_person or Decimal("0.00")
        return Decimal("0.00")

    def calc_dishes_total(self) -> Decimal:
        if self.meal_service_details:
            rows = self.per_meal_service_summary(apply_exchange=False)
            wants_any = any(row.get("wants_real_dishes") for row in rows)
            if wants_any:
                total = sum((row["dishes_total"] for row in rows), Decimal("0.00"))
                delivery_fee = self.resolved_real_dishes_flat_fee()
                total += delivery_fee
                return total.quantize(Decimal("0.01"))
        if not self.wants_real_dishes:
            return Decimal("0.00")
        per_person = self.resolved_real_dishes_price_per_person()
        flat = self.resolved_real_dishes_flat_fee()
        guests = Decimal(self.guest_count or 0)
        total = per_person * guests + flat
        return total.quantize(Decimal("0.01"))

    def recalc_totals(self):
        if not self.pk:
            self.food_price_per_person = Decimal("0.00")
            self.extras_total = Decimal("0.00")
            self.staff_total = Decimal("0.00")
            self.dishes_total = Decimal("0.00")
            self.subtotal_before_discount = Decimal("0.00")
            self.discount_applied = Decimal("0.00")
            self.vat_amount = Decimal("0.00")
            self.grand_total = Decimal("0.00")
            self.deposit_amount = Decimal("0.00")
            self.balance_due = Decimal("0.00")
            return

        food_pp = self.calc_food_price_per_person()
        extras = self.calc_extras_total()
        staff = self.calc_staff_total()
        dishes = self.calc_dishes_total()

        food_total = self.meal_grand_total()

        subtotal = food_total + extras + staff + dishes
        discount = self.discount_amount or Decimal("0.00")
        if discount < Decimal("0.00"):
            discount = Decimal("0.00")
        if discount > subtotal:
            discount = subtotal
        net = subtotal - discount
        vat = Decimal("0.00")
        if self.include_vat:
            vat_rate = (self.vat_percentage or Decimal("0.00")) / Decimal("100.0")
            vat = (net * vat_rate).quantize(Decimal("0.01"))
        grand = net + vat
        deposit_rate = (self.deposit_percentage or Decimal("0.00")) / Decimal("100.0")
        deposit = (grand * deposit_rate).quantize(Decimal("0.01"))
        received = self.deposit_received or Decimal("0.00")
        deposit_applied = received
        balance = grand - deposit_applied

        rate = self.exchange_rate or Decimal("1.00")
        if rate != Decimal("1.00"):
            food_pp = (food_pp * rate).quantize(Decimal("0.01"))
            extras = (extras * rate).quantize(Decimal("0.01"))
            staff = (staff * rate).quantize(Decimal("0.01"))
            dishes = (dishes * rate).quantize(Decimal("0.01"))
            subtotal = (subtotal * rate).quantize(Decimal("0.01"))
            discount = (discount * rate).quantize(Decimal("0.01"))
            vat = (vat * rate).quantize(Decimal("0.01"))
            grand = (grand * rate).quantize(Decimal("0.01"))
            deposit = (deposit * rate).quantize(Decimal("0.01"))
            deposit_applied = (deposit_applied * rate).quantize(Decimal("0.01"))
            balance = (balance * rate).quantize(Decimal("0.01"))

        self.food_price_per_person = food_pp
        self.extras_total = extras
        self.staff_total = staff
        self.dishes_total = dishes
        self.subtotal_before_discount = subtotal.quantize(Decimal("0.01"))
        self.discount_applied = discount.quantize(Decimal("0.01"))
        self.vat_amount = vat.quantize(Decimal("0.01"))
        self.grand_total = grand.quantize(Decimal("0.01"))
        self.deposit_amount = deposit
        self.balance_due = balance.quantize(Decimal("0.01"))

    @property
    def discount_display(self) -> Decimal:
        """Discount actually applied, in the estimate's display currency."""
        return self.discount_applied or Decimal("0.00")

    def save(self, *args, **kwargs):
        if not self.payment_terms and self.caterer_id:
            self.payment_terms = self.caterer.default_payment_terms
        self._prune_stale_manual_meal_totals()
        self.recalc_totals()
        super().save(*args, **kwargs)

    def meal_sections(self):
        """
        Returns a list of dicts with meal name, grouped categories, and totals for display.
        """
        plan = self.get_meal_plan()
        default_meal = plan[0]
        if not self.pk:
            return [
                {
                    "name": name,
                    "categories": [],
                    "kids_categories": [],
                    "price_per_guest": Decimal("0.00"),
                    "price_per_child": Decimal("0.00"),
                    "total": Decimal("0.00"),
                    "kids_total": Decimal("0.00"),
                }
                for name in plan
            ]
        choices = list(
            self.food_choices.filter(included=True)
            .select_related("menu_item", "menu_item__category")
            .order_by(
                models.F("menu_item__category__sort_order").asc(nulls_last=True),
                models.F("menu_item__category__name").asc(nulls_last=True),
                models.F("menu_item__sort_order_override").asc(nulls_last=True),
                "menu_item__name",
            )
        )
        sections = []
        overrides = self.manual_meal_totals or {}
        guest_counts = self.meal_guest_counts()
        rate = self.exchange_rate or Decimal("1.00")
        for meal_name in plan:
            meal_choices = [
                ch for ch in choices if (ch.meal_name or default_meal) == meal_name
            ]
            categories = {}
            kids_categories = {}
            for ch in meal_choices:
                category_name = (
                    ch.menu_item.category.name if ch.menu_item.category else "Chef's Selection"
                )
                target = categories
                if ch.menu_item and ch.menu_item.category:
                    cat_name = ch.menu_item.category.name.lower()
                    if "kid" in cat_name or "child" in cat_name:
                        target = kids_categories
                target.setdefault(category_name, []).append(ch)

            def _price_for(items):
                price_pp_local = Decimal("0.00")
                for ch in items:
                    mi = ch.menu_item
                    servings = ch.servings_per_person or mi.default_servings_per_person
                    cost_per_person = mi.cost_per_serving * servings
                    price_pp_local += cost_per_person * mi.markup
                return price_pp_local.quantize(Decimal("0.01"))

            adult_items = [c for items in categories.values() for c in items]
            kids_items = [c for items in kids_categories.values() for c in items]

            price_pp = _price_for(adult_items)
            price_pp_kids = _price_for(kids_items)
            override_value = overrides.get(meal_name)
            if override_value not in (None, ""):
                try:
                    price_pp = Decimal(str(override_value)).quantize(Decimal("0.01"))
                except Exception:
                    pass

            counts_override = guest_counts.get(meal_name) or {}
            meal_guest_count = counts_override.get("adults", Decimal(self.guest_count or 0))
            meal_guest_kids = counts_override.get("kids", Decimal(self.guest_count_kids or 0))

            # Apply discounted adult price for kids when a discount is configured,
            # or when there are no kids-specific menu items to price from.
            if meal_guest_kids and (not kids_items or self.kids_discount_percentage):
                try:
                    pct = Decimal(str(self.kids_discount_percentage or "0")).quantize(Decimal("0.01"))
                except Exception:
                    pct = Decimal("0.00")
                pct = min(max(pct, Decimal("0.00")), Decimal("100.00"))
                discount_factor = (Decimal("100.00") - pct) / Decimal("100.00")
                price_pp_kids = (price_pp * discount_factor).quantize(Decimal("0.01"))

            sections.append(
                {
                    "name": meal_name,
                    "categories": [
                        {"name": cat, "choices": items}
                        for cat, items in categories.items()
                    ],
                    "kids_categories": [
                        {"name": f"{cat} (Kids)", "choices": items}
                        for cat, items in kids_categories.items()
                    ],
                    "price_per_guest": (price_pp * rate).quantize(Decimal("0.01")),
                    "price_per_child": (price_pp_kids * rate).quantize(Decimal("0.01")),
                    "total": (price_pp * meal_guest_count * rate).quantize(Decimal("0.01")),
                    "kids_total": (price_pp_kids * meal_guest_kids * rate).quantize(Decimal("0.01")),
                    "guest_count": meal_guest_count,
                    "guest_count_kids": meal_guest_kids,
                }
            )
        return sections

    def meal_grand_total(self):
        total = Decimal("0.00")
        for section in self.meal_sections():
            total += section["total"] + section.get("kids_total", Decimal("0.00"))
        return total.quantize(Decimal("0.01")) if total else Decimal("0.00")

    def calc_tablecloth_total(self) -> Decimal:
        total = Decimal("0.00")
        for row in self.tablecloth_rows():
            if row.get("extra_charge") is None:
                continue
            total += row.get("total") or Decimal("0.00")
        return total.quantize(Decimal("0.01"))

    def tablecloth_rows(self):
        """
        Returns normalized per-meal tablecloth rows for display and math.
        """
        data = self.tablecloth_details or {}
        plan = list(self.get_meal_plan())
        extra_keys = [k for k in data.keys() if k not in plan]
        ordered_meals = plan + extra_keys

        rows = []
        for meal in ordered_meals:
            entry = data.get(meal) or {}
            name = (entry.get("name") or entry.get("choice") or "").strip()
            qty = self._clean_decimal(entry.get("quantity"), Decimal("0.00")) or Decimal("0.00")
            price = self._clean_decimal(entry.get("extra_charge"), None)

            has_price = price not in (None, Decimal("0.00"))
            if not name and (qty in (None, Decimal("0.00"))) and not has_price:
                continue

            price_val = price if has_price else None
            total = Decimal("0.00")
            if price_val is not None:
                total = (price_val * qty).quantize(Decimal("0.01"))

            rows.append(
                {
                    "meal": meal,
                    "name": name,
                    "quantity": qty.quantize(Decimal("0.01")),
                    "extra_charge": price_val.quantize(Decimal("0.01")) if price_val is not None else None,
                    "total": total,
                }
            )

        return rows

    def uses_real_dishes_anywhere(self) -> bool:
        if self.wants_real_dishes:
            return True
        details = self.meal_service_details or {}
        for raw in details.values():
            wants = raw.get("wants_real_dishes")
            if isinstance(wants, str):
                wants = wants.lower() in {"1", "true", "yes", "on"}
            if wants:
                return True
        return False


class KiddushEstimate(Estimate):
    class Meta:
        proxy = True
        verbose_name = "Kiddush estimate"
        verbose_name_plural = "Kiddush estimates"


class EstimateFoodChoice(models.Model):
    estimate = models.ForeignKey(
        Estimate, on_delete=models.CASCADE, related_name="food_choices"
    )
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE, related_name="estimate_choices"
    )
    meal_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Optional meal label (e.g. Friday Dinner) for multi-meal estimates.",
    )
    included = models.BooleanField(default=True)
    servings_per_person = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="If blank, uses menu item's default",
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("estimate", "menu_item", "meal_name")

    def __str__(self):
        return f"{self.menu_item.name} for {self.estimate}"


class EstimateExtraItem(models.Model):
    estimate = models.ForeignKey(
        Estimate, on_delete=models.CASCADE, related_name="extra_lines"
    )
    extra_item = models.ForeignKey(
        ExtraItem, on_delete=models.CASCADE, related_name="estimate_lines"
    )
    quantity = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal("1.00")
    )
    override_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="If set, replaces automatic price calculation",
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Extra line"
        verbose_name_plural = "Extra lines"

    def __str__(self):
        return f"{self.extra_item.name} for {self.estimate}"


class EstimateExpenseEntry(models.Model):
    estimate = models.ForeignKey(
        Estimate,
        on_delete=models.CASCADE,
        related_name="expense_entries",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="estimate_expense_entries",
    )
    receipt_image = models.FileField(
        upload_to="estimate_expenses/receipts/%Y/%m/%d/",
        null=True,
        blank=True,
    )
    voice_note = models.FileField(
        upload_to="estimate_expenses/voice_notes/%Y/%m/%d/",
        null=True,
        blank=True,
    )
    voice_note_duration_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
    )
    expense_text = models.CharField(
        max_length=255,
        blank=True,
        help_text="Short expense line item (e.g. vegetables, gas, waiter tip).",
    )
    expense_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    is_manual_only = models.BooleanField(
        default=False,
        help_text="True when the entry was added manually without receipt/audio files.",
    )
    note_text = models.TextField(
        blank=True,
        help_text="Internal note/transcript for the voice recording.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Estimate expense entry"
        verbose_name_plural = "Estimate expense entries"

    def __str__(self):
        label = self.expense_text or "Expense"
        return f"{label} for estimate #{self.estimate_id}"


class EstimateStaffTimeEntry(models.Model):
    estimate = models.ForeignKey(
        Estimate,
        on_delete=models.CASCADE,
        related_name="staff_time_entries",
    )
    role = models.CharField(
        max_length=20,
        choices=STAFF_ROLE_CHOICES,
    )
    worker_first_name = models.CharField(max_length=120)
    hourly_rate = models.DecimalField(max_digits=8, decimal_places=2)
    punched_in_at = models.DateTimeField(default=timezone.now)
    punched_out_at = models.DateTimeField(null=True, blank=True)
    total_hours = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    total_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    applied_to_expenses = models.BooleanField(default=False)
    expense_entry = models.ForeignKey(
        "EstimateExpenseEntry",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="staff_time_entries",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_time_entries_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-punched_in_at"]
        verbose_name = "Estimate staff time entry"
        verbose_name_plural = "Estimate staff time entries"

    def __str__(self):
        return f"{self.worker_first_name} ({self.get_role_display()}) - estimate #{self.estimate_id}"

    def punch_out(self, when=None):
        if self.punched_out_at:
            return
        when = when or timezone.now()
        if when < self.punched_in_at:
            when = self.punched_in_at
        self.punched_out_at = when
        seconds = (self.punched_out_at - self.punched_in_at).total_seconds()
        hours = Decimal(str(seconds / 3600)) if seconds > 0 else Decimal("0.00")
        self.total_hours = hours.quantize(Decimal("0.01"))
        self.total_cost = (self.total_hours * (self.hourly_rate or Decimal("0.00"))).quantize(
            Decimal("0.01")
        )


class ShoppingList(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="shopping_lists",
    )
    estimate = models.ForeignKey(
        Estimate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shopping_lists",
        help_text="Optional estimate reference used for context only.",
    )
    title = models.CharField(max_length=200, blank=True)
    execution_started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shopping_lists_execution_started",
    )
    execution_started_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Soft-delete marker. Keeps historical items for catalog memory.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shopping_lists_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-created_at"]
        verbose_name = "Shopping list"
        verbose_name_plural = "Shopping lists"

    def __str__(self):
        if self.title:
            return self.title
        return f"Shopping list #{self.pk}"


class ShoppingListItem(models.Model):
    shopping_list = models.ForeignKey(
        ShoppingList,
        on_delete=models.CASCADE,
        related_name="items",
    )
    item_name = models.CharField(max_length=255)
    item_type = models.CharField(
        max_length=120,
        blank=True,
        help_text="Optional variant, e.g. pack size, dry/fresh, jar, etc.",
    )
    item_unit = models.CharField(
        max_length=60,
        blank=True,
        help_text="Optional quantity unit, e.g. Kg, Pieces, Cans.",
    )
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("1.00"),
    )
    collaboration_note = models.CharField(
        max_length=20,
        choices=[
            ("", "None"),
            ("COMBINED", "Combined"),
            ("ADDED", "Added"),
        ],
        blank=True,
        default="",
        help_text="Collaboration marker shown during shared list execution.",
    )
    is_completed = models.BooleanField(
        default=False,
        help_text="Checked off/purchased on a shopping run.",
    )
    category = models.CharField(
        max_length=30,
        choices=SHOPPING_CATEGORY_CHOICES,
        default="OTHER",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shopping_list_items_created",
    )
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shopping_list_items_completed",
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = [
            "is_completed",
            "category",
            "item_name",
            "item_type",
            "item_unit",
            "created_at",
        ]
        verbose_name = "Shopping list item"
        verbose_name_plural = "Shopping list items"

    def __str__(self):
        detail_bits = []
        if self.item_type:
            detail_bits.append(self.item_type)
        if self.item_unit:
            detail_bits.append(self.item_unit)
        if detail_bits:
            detail = ", ".join(detail_bits)
            return f"{self.item_name} ({detail}) x {self.quantity}"
        return f"{self.item_name} x {self.quantity}"

    def save(self, *args, **kwargs):
        self.item_name = " ".join((self.item_name or "").split()).strip()
        self.item_type = " ".join((self.item_type or "").split()).strip()
        self.item_unit = " ".join((self.item_unit or "").split()).strip()
        if not self.quantity or self.quantity <= Decimal("0.00"):
            self.quantity = Decimal("1.00")
        self.quantity = Decimal(self.quantity).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)


def _normalize_planner_code(value):
    normalized = slugify((value or "").strip().replace("/", " "))
    return normalized.replace("-", "_")


class EstimatePlannerEntry(models.Model):
    estimate = models.ForeignKey(
        Estimate,
        on_delete=models.CASCADE,
        related_name="planner_entries",
    )
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="planner_entries",
    )
    section = models.CharField(
        max_length=30,
        choices=PLANNER_SECTION_CHOICES,
        default="DECOR",
    )
    group_code = models.CharField(
        max_length=80,
        blank=True,
        help_text="Planner subgroup code (e.g. table_cloths, furniture).",
    )
    item_code = models.CharField(
        max_length=80,
        blank=True,
        help_text="Optional item type code inside a subgroup (e.g. floral, chairs).",
    )
    data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Field-value payload for this planner line.",
    )
    notes = models.TextField(blank=True)
    is_checked = models.BooleanField(
        default=False,
        help_text="Checklist marker used in planning board and PDFs.",
    )
    sort_order = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planner_entries_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planner_entries_updated",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "sort_order", "created_at"]
        verbose_name = "Estimate planner entry"
        verbose_name_plural = "Estimate planner entries"

    def __str__(self):
        label = self.group_code or "planner"
        if self.item_code:
            label = f"{label}/{self.item_code}"
        return f"{self.estimate_id} - {self.section} - {label}"

    def save(self, *args, **kwargs):
        self.group_code = _normalize_planner_code(self.group_code or "")
        self.item_code = _normalize_planner_code(self.item_code or "")
        cleaned = {}
        if isinstance(self.data, dict):
            for raw_key, raw_value in self.data.items():
                key = " ".join(str(raw_key or "").split()).strip()
                if not key:
                    continue
                if raw_value is None:
                    continue
                value = " ".join(str(raw_value).split()).strip()
                if value == "":
                    continue
                cleaned[key] = value
        self.data = cleaned
        self.notes = " ".join((self.notes or "").split()).strip()
        if not self.caterer_id and self.estimate_id:
            self.caterer_id = self.estimate.caterer_id
        super().save(*args, **kwargs)


class PlannerFieldMemory(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="planner_field_memory",
    )
    section = models.CharField(
        max_length=30,
        choices=PLANNER_SECTION_CHOICES,
        default="DECOR",
    )
    group_code = models.CharField(max_length=80, blank=True)
    item_code = models.CharField(max_length=80, blank=True)
    field_code = models.CharField(max_length=120)
    value = models.CharField(max_length=255)
    value_key = models.CharField(max_length=255, db_index=True)
    usage_count = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "group_code", "item_code", "field_code", "value"]
        unique_together = (
            "caterer",
            "section",
            "group_code",
            "item_code",
            "field_code",
            "value_key",
        )
        verbose_name = "Planner field memory"
        verbose_name_plural = "Planner field memory"

    def __str__(self):
        return f"{self.caterer.name} / {self.section} / {self.field_code}: {self.value}"

    def save(self, *args, **kwargs):
        self.group_code = _normalize_planner_code(self.group_code or "")
        self.item_code = _normalize_planner_code(self.item_code or "")
        self.field_code = _normalize_planner_code(self.field_code or "")
        self.value = " ".join((self.value or "").split()).strip()
        self.value_key = (self.value or "").lower()
        if self.usage_count < 1:
            self.usage_count = 1
        super().save(*args, **kwargs)


class PlannerFieldCard(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="planner_field_cards",
    )
    section = models.CharField(
        max_length=30,
        choices=PLANNER_SECTION_CHOICES,
        default="DECOR",
    )
    group_code = models.CharField(max_length=80, blank=True)
    item_code = models.CharField(max_length=80, blank=True)
    field_code = models.CharField(max_length=120)
    field_label = models.CharField(max_length=120)
    value_options = models.JSONField(default=list, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planner_field_cards_updated",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "group_code", "item_code", "sort_order", "field_label"]
        unique_together = (
            "caterer",
            "section",
            "group_code",
            "item_code",
            "field_code",
        )
        verbose_name = "Planner field card"
        verbose_name_plural = "Planner field cards"

    def __str__(self):
        label = self.group_code or "planner"
        if self.item_code:
            label = f"{label}/{self.item_code}"
        return f"{self.caterer.name} / {self.section} / {label}: {self.field_label}"

    def save(self, *args, **kwargs):
        self.group_code = _normalize_planner_code(self.group_code or "")
        self.item_code = _normalize_planner_code(self.item_code or "")
        self.field_code = _normalize_planner_code(self.field_code or "")
        self.field_label = " ".join((self.field_label or "").split()).strip()
        cleaned_values = []
        seen = set()
        if isinstance(self.value_options, list):
            for raw in self.value_options:
                value = " ".join(str(raw or "").split()).strip()
                if not value:
                    continue
                key = value.lower()
                if key in seen:
                    continue
                seen.add(key)
                cleaned_values.append(value)
        self.value_options = cleaned_values
        super().save(*args, **kwargs)


class PlannerOptionCard(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="planner_option_cards",
    )
    section = models.CharField(
        max_length=30,
        choices=PLANNER_SECTION_CHOICES,
        default="DECOR",
    )
    group_code = models.CharField(max_length=80, blank=True)
    item_code = models.CharField(max_length=80)
    item_label = models.CharField(max_length=120)
    sort_order = models.PositiveIntegerField(default=0)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planner_option_cards_updated",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "group_code", "sort_order", "item_label", "item_code"]
        unique_together = (
            "caterer",
            "section",
            "group_code",
            "item_code",
        )
        verbose_name = "Planner option card"
        verbose_name_plural = "Planner option cards"

    def __str__(self):
        label = self.group_code or "planner"
        return f"{self.caterer.name} / {self.section} / {label}: {self.item_label}"

    def save(self, *args, **kwargs):
        self.group_code = _normalize_planner_code(self.group_code or "")
        self.item_code = _normalize_planner_code(self.item_code or "")
        self.item_label = " ".join((self.item_label or "").split()).strip()
        if not self.item_label:
            self.item_label = self.item_code.replace("_", " ").title()
        super().save(*args, **kwargs)


class PlannerOptionIcon(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="planner_option_icons",
    )
    section = models.CharField(
        max_length=30,
        choices=PLANNER_SECTION_CHOICES,
        default="DECOR",
    )
    group_code = models.CharField(max_length=80, blank=True)
    item_code = models.CharField(max_length=80, blank=True)
    icon_key = models.CharField(
        max_length=40,
        choices=PLANNER_ICON_KEY_CHOICES,
        default="circle",
    )
    is_manual_override = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="planner_option_icons_updated",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["section", "group_code", "item_code"]
        unique_together = (
            "caterer",
            "section",
            "group_code",
            "item_code",
        )
        verbose_name = "Planner option icon"
        verbose_name_plural = "Planner option icons"

    def __str__(self):
        label = self.group_code or "planner"
        if self.item_code:
            label = f"{label}/{self.item_code}"
        return f"{self.caterer.name} / {self.section} / {label}: {self.icon_key}"

    def save(self, *args, **kwargs):
        self.group_code = _normalize_planner_code(self.group_code or "")
        self.item_code = _normalize_planner_code(self.item_code or "")
        if not self.icon_key:
            self.icon_key = "circle"
        super().save(*args, **kwargs)


class CatererUserAccess(models.Model):
    caterer = models.ForeignKey(
        CatererAccount,
        on_delete=models.CASCADE,
        related_name="user_accesses",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="caterer_accesses",
    )
    can_access_mobile_app = models.BooleanField(default=True)
    can_add_expenses = models.BooleanField(default=True)
    can_view_job_billing = models.BooleanField(default=False)
    can_manage_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("caterer", "user")
        ordering = ["caterer__name", "user__username"]
        verbose_name = "Caterer user access"
        verbose_name_plural = "Caterer user access"

    def __str__(self):
        return f"{self.user} access for {self.caterer}"


class XpenzMobileToken(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="xpenz_mobile_token",
    )
    key = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "X Planner mobile token"
        verbose_name_plural = "X Planner mobile tokens"

    def __str__(self):
        return f"X Planner token for {self.user}"

    @staticmethod
    def generate_key():
        return secrets.token_hex(32)

    def rotate(self, save=True):
        self.key = self.generate_key()
        if save:
            self.save()
        return self.key

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = self.generate_key()
        super().save(*args, **kwargs)


class TastingAppointment(models.Model):
    """
    Scheduler entry for tastings or meetings.
    """

    TYPE_CHOICES = [
        ("TASTING", "Tasting"),
        ("MEETING", "Meeting"),
    ]
    STATUS_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("COMPLETED", "Completed"),
        ("CANCELED", "Canceled"),
    ]

    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="appointments"
    )
    estimate = models.ForeignKey(
        Estimate,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="appointments",
        help_text="Optional link to an estimate so client info stays in sync.",
    )
    title = models.CharField(max_length=200)
    start_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    appointment_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="TASTING")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="SCHEDULED")
    location = models.CharField(max_length=255, blank=True)
    client_name = models.CharField(max_length=200, blank=True)
    client_email = models.EmailField(blank=True)
    client_phone = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_at"]
        verbose_name = "Tasting / meeting"
        verbose_name_plural = "Tastings / meetings"

    def __str__(self):
        return f"{self.title} ({self.caterer.name})"


class TrialRequest(models.Model):
    """
    Public 30-day trial request captured from the marketing page.
    """

    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Trial request"
        verbose_name_plural = "Trial requests"

    def __str__(self):
        return f"{self.name} ({self.email or self.phone})"


class TrialPaymentLink(models.Model):
    """
    Optional payment link for expired trials.
    """

    caterer = models.OneToOneField(
        CatererAccount, on_delete=models.CASCADE, related_name="trial_payment_link"
    )
    url = models.URLField(help_text="Payment link to restart after trial.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.caterer.name} payment link"


class ClientProfile(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="clients"
    )
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    birthday = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        unique_together = ("caterer", "email", "phone")

    def __str__(self):
        return f"{self.name} ({self.caterer.name})"


class ClientInquiry(models.Model):
    STATUS_CHOICES = [
        ("NEW", "New"),
        ("IN_PROGRESS", "In progress"),
        ("WON", "Won"),
        ("LOST", "Lost"),
    ]

    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="inquiries"
    )
    contact_name = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    preferred_contact_method = models.CharField(max_length=20, blank=True)
    event_type = models.CharField(max_length=100, blank=True)
    event_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="NEW"
    )
    converted_to_client = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.contact_name} – {self.caterer.name}"


class CatererTask(models.Model):
    caterer = models.ForeignKey(
        CatererAccount, on_delete=models.CASCADE, related_name="tasks"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    related_inquiry = models.ForeignKey(
        ClientInquiry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed", "due_date", "-created_at"]

    def __str__(self):
        return f"{self.title} ({self.caterer.name})"


SCHEDULE_DISPLAY_CHOICES = [
    ("time", "Start time"),
    ("range", "Start - end"),
    ("none", "No time"),
]

# Default segment library for the event schedule generator. Minutes are the
# fallback durations used when a caterer has not saved their own defaults.
SCHEDULE_SEGMENT_LIBRARY = [
    {"label": "Party Starts", "minutes": 30, "display": "time", "show_duration": False},
    {"label": "Evening Music", "minutes": 0, "display": "none", "show_duration": False},
    {"label": "Welcoming Guests", "minutes": 30, "display": "range", "show_duration": False},
    {"label": "Starters", "minutes": 45, "display": "range", "show_duration": False},
    {"label": "Sium", "minutes": 20, "display": "range", "show_duration": False},
    {"label": "First Dance", "minutes": 25, "display": "time", "show_duration": True},
    {"label": "Main Meal", "minutes": 20, "display": "time", "show_duration": False},
    {"label": "Speeches", "minutes": 15, "display": "time", "show_duration": False},
    {"label": "Second Dance", "minutes": 30, "display": "time", "show_duration": True},
    {"label": "Maariv", "minutes": 15, "display": "time", "show_duration": False},
    {"label": "Dessert", "minutes": 15, "display": "time", "show_duration": False},
    {"label": "Dessert Reception", "minutes": 30, "display": "time", "show_duration": False},
    {"label": "Third Dance", "minutes": 30, "display": "time", "show_duration": True},
    {"label": "Slide Show", "minutes": 15, "display": "time", "show_duration": False},
    {"label": "Benching", "minutes": 5, "display": "time", "show_duration": False},
    {"label": "Kumzitz", "minutes": 10, "display": "time", "show_duration": False},
    {"label": "Last Dance", "minutes": 40, "display": "time", "show_duration": False},
    {"label": "Party Ends", "minutes": 0, "display": "time", "show_duration": False},
]

SCHEDULE_DEFAULT_ORDER = [
    "Party Starts",
    "Evening Music",
    "First Dance",
    "Main Meal",
    "Speeches",
    "Second Dance",
    "Maariv",
    "Dessert",
    "Slide Show",
    "Benching",
    "Last Dance",
    "Party Ends",
]

SCHEDULE_FONT_CHOICES = [
    ("HANDWRITTEN", "Handwritten"),
    ("PLAYFUL", "Playful bold"),
    ("CLASSIC", "Classic serif"),
    ("MODERN", "Clean modern"),
]

# Google Fonts family per style (see event_schedule_sheet_styles.html).
SCHEDULE_FONT_FAMILIES = {
    "HANDWRITTEN": "Architects Daughter",
    "PLAYFUL": "Comic Neue",
    "CLASSIC": "Cormorant Garamond",
    "MODERN": "Montserrat",
}

SCHEDULE_SEPARATOR_CHOICES = [
    ("-", "Dash ( - )"),
    (">", "Arrow ( > )"),
    ("", "None"),
]

# Stays under Django's default 2.5 MB request body limit.
SCHEDULE_LOGO_MAX_CHARS = 2_000_000


def _schedule_time_label(total_minutes):
    hour = (total_minutes // 60) % 24
    return f"{hour % 12 or 12}:{total_minutes % 60:02d}"


def clean_schedule_segments(raw_segments):
    """Normalize a list of segment dicts posted from the schedule editor."""
    display_codes = {code for code, _ in SCHEDULE_DISPLAY_CHOICES}
    cleaned = []
    if not isinstance(raw_segments, list):
        return cleaned
    for raw in raw_segments[:60]:
        if not isinstance(raw, dict):
            continue
        label = " ".join(str(raw.get("label") or "").split())[:120]
        if not label:
            continue
        try:
            minutes = int(raw.get("minutes") or 0)
        except (TypeError, ValueError):
            minutes = 0
        display = raw.get("display")
        cleaned.append(
            {
                "label": label,
                "minutes": max(0, min(minutes, 24 * 60)),
                "display": display if display in display_codes else "time",
                "show_duration": bool(raw.get("show_duration")),
            }
        )
    return cleaned


class EventSchedule(models.Model):
    estimate = models.OneToOneField(
        Estimate,
        on_delete=models.CASCADE,
        related_name="event_schedule",
    )
    title = models.CharField(
        max_length=120,
        blank=True,
        help_text="Header title. Leave blank to use '<event type> Schedule'.",
    )
    logo_data = models.TextField(
        blank=True,
        help_text="Event logo stored as an image data URI so it survives deploys.",
    )
    start_time = models.TimeField(default=time(19, 30))
    segments = models.JSONField(default=list, blank=True)
    font_style = models.CharField(
        max_length=20,
        choices=SCHEDULE_FONT_CHOICES,
        default="HANDWRITTEN",
    )
    text_color = models.CharField(max_length=7, default="#6b7353")
    separator = models.CharField(
        max_length=2,
        choices=SCHEDULE_SEPARATOR_CHOICES,
        default="-",
        blank=True,
    )
    show_bsd = models.BooleanField(
        default=False,
        help_text='Show בס"ד in the top corner.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Event schedule"
        verbose_name_plural = "Event schedules"

    def __str__(self):
        return f"{self.display_title} – {self.estimate}"

    @property
    def display_title(self):
        if self.title:
            return self.title
        event_type = (self.estimate.event_type or "").strip() if self.estimate_id else ""
        return f"{event_type} Schedule" if event_type else "Event Schedule"

    def rows(self):
        current = self.start_time.hour * 60 + self.start_time.minute
        rows = []
        for segment in clean_schedule_segments(self.segments):
            start = current
            current += segment["minutes"]
            if segment["display"] == "range":
                time_text = f"{_schedule_time_label(start)} - {_schedule_time_label(current)}"
            elif segment["display"] == "time":
                time_text = _schedule_time_label(start)
            else:
                time_text = ""
            duration_text = ""
            if segment["show_duration"] and segment["minutes"]:
                duration_text = f"({segment['minutes']} min)"
            rows.append(
                {
                    "label": segment["label"],
                    "time_text": time_text,
                    "duration_text": duration_text,
                }
            )
        return rows

    @staticmethod
    def default_segments(caterer=None):
        overrides = {}
        if caterer is not None and isinstance(caterer.schedule_segment_defaults, dict):
            overrides = caterer.schedule_segment_defaults
        library = {row["label"]: row for row in schedule_segment_library(overrides)}
        return [dict(library[label]) for label in SCHEDULE_DEFAULT_ORDER]


def schedule_segment_library(overrides=None):
    """Segment presets with caterer-saved minutes applied on top."""
    overrides = overrides or {}
    library = []
    for row in SCHEDULE_SEGMENT_LIBRARY:
        preset = dict(row)
        saved = overrides.get(preset["label"].lower())
        if isinstance(saved, int) and saved >= 0:
            preset["minutes"] = saved
        library.append(preset)
    return library
