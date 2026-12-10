from django.db import migrations


def seed_testimonials(apps, schema_editor):
    Testimonial = apps.get_model('finance_app', 'Testimonial')
    if Testimonial.objects.exists():
        return
    Testimonial.objects.bulk_create([
        Testimonial(
            author_name="Ramesh Kumar",
            author_detail="Merchant, Chennai",
            quote="Got my gold loan in under 30 minutes! The process was smooth and the staff was very helpful. Highly recommended!",
            rating=5,
            display_order=1,
            is_active=True,
        ),
        Testimonial(
            author_name="Priya Sharma",
            author_detail="Teacher, Mumbai",
            quote="The personal loan helped me fund my daughter's education. Very transparent interest rates and no hidden charges.",
            rating=5,
            display_order=2,
            is_active=True,
        ),
        Testimonial(
            author_name="Abdul Rahman",
            author_detail="Business Owner, Hyderabad",
            quote="Business loan approved within 3 days. The EMI dashboard is very user-friendly. Will definitely use again.",
            rating=4,
            display_order=3,
            is_active=True,
        ),
    ])


def unseed_testimonials(apps, schema_editor):
    Testimonial = apps.get_model('finance_app', 'Testimonial')
    Testimonial.objects.filter(
        author_name__in=["Ramesh Kumar", "Priya Sharma", "Abdul Rahman"]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('finance_app', '0002_testimonial'),
    ]

    operations = [
        migrations.RunPython(seed_testimonials, unseed_testimonials),
    ]
