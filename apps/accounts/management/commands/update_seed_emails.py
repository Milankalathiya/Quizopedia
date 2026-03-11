"""
Updates email addresses of existing seed users to real Gmail accounts.
Run: python manage.py update_seed_emails
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Updates seed user emails to real Gmail addresses'

    def handle(self, *args, **options):
        from apps.accounts.models import User

        updates = {
            'seed_admin':     'kalthiyamilan@gmail.com',
            'seed_mkcollege': 'dhullyashl01@gmail.com',
            'seed_recruiter': 'rajurastogijob@gmail.com',
            'seed_milan':     'kalthiyamilan@gmail.com',
            'seed_priya':     'milankalthiya01@gmail.com',
            'seed_rahul':     'rajurastogijob@gmail.com',
            'seed_mansi':     'dhullyashl01@gmail.com',
            'seed_newhire':   'milankalthiya01@gmail.com',
            'seed_dropout':   'rajurastogijob@gmail.com',
        }

        updated = 0
        for username, email in updates.items():
            count = User.objects.filter(username=username).update(email=email)
            if count:
                self.stdout.write(f'  ✅  {username} → {email}')
                updated += count
            else:
                self.stdout.write(f'  ⚠️  {username} not found (run seed_data first)')

        self.stdout.write(self.style.SUCCESS(f'\nUpdated {updated} users with real email addresses.'))
        self.stdout.write('\nNow configure Gmail SMTP in your .env file to send real emails.')
        self.stdout.write('See .env.example for instructions.')
