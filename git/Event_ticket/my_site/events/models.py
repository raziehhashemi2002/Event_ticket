from django.db import models
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Event(models.Model):
    #  تعریف رویداد شامل مکان برگزاري، مبلغ ثبت نام، زمان برگزاري
    organizer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='organized_events'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='عنوان رویداد'
    )

    # مکان برگزاری
    location = models.CharField(
        max_length=300,
        verbose_name='مکان برگزاری'
    )

    # مبلغ ثبت نام
    price = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        verbose_name='مبلغ ثبت نام',
        default=0,
        validators=[MinValueValidator(0)]
    )

    # زمان برگزاری
    event_date = models.DateTimeField(
        verbose_name='زمان برگزاری'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'رویداد'
        verbose_name_plural = 'رویدادها'
        ordering = ['-event_date']

    def __str__(self):
        return self.title

    def is_upcoming(self):
        """ ثبت نام در رویدادي که هنوز برگزار نشده"""
        return self.event_date > timezone.now()

    def get_registrations_count(self):
        """تعداد کل ثبت‌نام‌ها"""
        return self.registrations.count()


class DiscountCode(models.Model):
    #  تعریف کدهاي تخفیف براي ثبت نام
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='discount_codes'
    )

    code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='کد تخفیف'
    )

    discount_percent = models.PositiveIntegerField(
        default=10,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name='درصد تخفیف'
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'کد تخفیف'
        verbose_name_plural = 'کدهای تخفیف'

    def __str__(self):
        return f"{self.code} - {self.discount_percent}%"

    def is_valid(self):
        return self.is_active


class EventRegistration(models.Model):
    # o مشاهده مشخصات ثبتنامیهاي یک رویداد
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_registrations'
    )

    #  قابلیت ثبت نام براي تعداد بیش از یک نفر
    number_of_tickets = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='تعداد بلیط'
    )

    #  استفاده از کد تخفیف
    discount_code = models.ForeignKey(
        DiscountCode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    # محاسبه قیمت نهایی
    final_price = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        verbose_name='قیمت نهایی'
    )

    registered_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'ثبت‌نام رویداد'
        verbose_name_plural = 'ثبت‌نام‌های رویداد'
        unique_together = ['event', 'user']  # جلوگیری از ثبت‌نام تکراری

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.number_of_tickets} بلیط)"

    def save(self, *args, **kwargs):
        # محاسبه قیمت پایه
        base_price = self.event.price * self.number_of_tickets

        # اعمال تخفیف اگر کد معتبر باشد
        if self.discount_code and self.discount_code.is_valid():
            discount_amount = (base_price * self.discount_code.discount_percent) / 100
            self.final_price = base_price - discount_amount
        else:
            self.final_price = base_price

        super().save(*args, **kwargs)

    def get_participant_details(self):
        """o مشاهده مشخصات ثبتنامیهاي یک رویداد"""
        return {
            'username': self.user.username,
            'email': self.user.email,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'number_of_tickets': self.number_of_tickets,
            'final_price': self.final_price,
            'registered_at': self.registered_at,
            'used_discount': bool(self.discount_code)
        }
