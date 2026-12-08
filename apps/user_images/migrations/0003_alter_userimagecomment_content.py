from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('user_images', '0002_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='userimagecomment',
            name='content',
            field=models.TextField(),
        ),
    ]
