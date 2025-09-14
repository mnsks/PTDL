#!/usr/bin/env python3
"""
Script de déploiement automatisé pour PTDL
Supporte le déploiement en développement et production
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

class PTDLDeployer:
    def __init__(self, environment='development'):
        self.environment = environment
        self.project_root = Path(__file__).parent
        self.venv_path = self.project_root / 'venv'
        
    def log(self, message, level='INFO'):
        """Affiche un message de log avec timestamp"""
        import datetime
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {level}: {message}")
        
    def run_command(self, command, check=True):
        """Exécute une commande shell"""
        self.log(f"Exécution: {command}")
        try:
            result = subprocess.run(command, shell=True, check=check, 
                                  capture_output=True, text=True)
            if result.stdout:
                self.log(f"Sortie: {result.stdout.strip()}")
            return result
        except subprocess.CalledProcessError as e:
            self.log(f"Erreur lors de l'exécution: {e}", 'ERROR')
            if e.stderr:
                self.log(f"Erreur détaillée: {e.stderr.strip()}", 'ERROR')
            raise
            
    def check_python_version(self):
        """Vérifie la version de Python"""
        self.log("Vérification de la version Python...")
        if sys.version_info < (3, 8):
            raise RuntimeError("Python 3.8+ requis")
        self.log(f"Python {sys.version} OK")
        
    def setup_virtual_environment(self):
        """Configure l'environnement virtuel"""
        self.log("Configuration de l'environnement virtuel...")
        
        if not self.venv_path.exists():
            self.log("Création de l'environnement virtuel...")
            self.run_command(f"python -m venv {self.venv_path}")
        else:
            self.log("Environnement virtuel existant trouvé")
            
        # Activation et mise à jour pip
        if os.name == 'nt':  # Windows
            pip_path = self.venv_path / 'Scripts' / 'pip.exe'
            python_path = self.venv_path / 'Scripts' / 'python.exe'
        else:  # Unix/Linux/MacOS
            pip_path = self.venv_path / 'bin' / 'pip'
            python_path = self.venv_path / 'bin' / 'python'
            
        self.run_command(f'"{pip_path}" install --upgrade pip')
        return python_path, pip_path
        
    def install_dependencies(self, pip_path):
        """Installe les dépendances"""
        self.log("Installation des dépendances...")
        requirements_file = self.project_root / 'requirements.txt'
        
        if requirements_file.exists():
            self.run_command(f'"{pip_path}" install -r "{requirements_file}"')
        else:
            self.log("Fichier requirements.txt non trouvé", 'WARNING')
            
    def setup_environment_file(self):
        """Configure le fichier .env"""
        env_file = self.project_root / '.env'
        
        if not env_file.exists():
            self.log("Création du fichier .env...")
            env_template = f"""# Configuration PTDL - {self.environment.upper()}
DEBUG={'True' if self.environment == 'development' else 'False'}
SECRET_KEY=your-secret-key-here-change-in-production
DATABASE_URL=sqlite:///db.sqlite3

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=noreply@ptdl.com

# Site Configuration
SITE_URL=http://localhost:8000
ALLOWED_HOSTS=localhost,127.0.0.1

# Cache et Celery (pour production)
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
"""
            with open(env_file, 'w', encoding='utf-8') as f:
                f.write(env_template)
            self.log("Fichier .env créé. Veuillez le configurer avec vos valeurs.")
        else:
            self.log("Fichier .env existant trouvé")
            
    def setup_database(self, python_path):
        """Configure la base de données"""
        self.log("Configuration de la base de données...")
        
        # Définir les settings selon l'environnement
        settings_module = f"PTDL.settings.{self.environment}"
        env = os.environ.copy()
        env['DJANGO_SETTINGS_MODULE'] = settings_module
        
        # Migrations
        self.log("Application des migrations...")
        self.run_command(f'"{python_path}" manage.py makemigrations')
        self.run_command(f'"{python_path}" manage.py migrate')
        
        # Collecte des fichiers statiques pour la production
        if self.environment == 'production':
            self.log("Collecte des fichiers statiques...")
            self.run_command(f'"{python_path}" manage.py collectstatic --noinput')
            
        # Chargement des fixtures de démonstration
        fixtures_file = self.project_root / 'docs' / 'fixtures_simple_demo.json'
        if fixtures_file.exists():
            self.log("Chargement des données de démonstration...")
            try:
                self.run_command(f'"{python_path}" manage.py loaddata "{fixtures_file}"')
            except subprocess.CalledProcessError:
                self.log("Données de démonstration déjà chargées ou erreur", 'WARNING')
                
    def create_superuser(self, python_path):
        """Crée un superutilisateur si nécessaire"""
        self.log("Vérification du superutilisateur...")
        
        # Vérifier s'il existe déjà un superutilisateur
        check_cmd = f'"{python_path}" manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); print(User.objects.filter(is_superuser=True).exists())"'
        result = self.run_command(check_cmd, check=False)
        
        if 'True' not in result.stdout:
            self.log("Création d'un superutilisateur...")
            self.log("Utilisez admin/admin123 pour vous connecter")
            create_cmd = f'''"{python_path}" manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@ptdl.com', 'admin123')
    print('Superutilisateur créé: admin/admin123')
else:
    print('Superutilisateur admin existe déjà')
"'''
            self.run_command(create_cmd)
        else:
            self.log("Superutilisateur existant trouvé")
            
    def run_tests(self, python_path):
        """Exécute les tests"""
        self.log("Exécution des tests...")
        try:
            self.run_command(f'"{python_path}" manage.py test --verbosity=2')
            self.log("Tous les tests sont passés ✓")
        except subprocess.CalledProcessError:
            self.log("Certains tests ont échoué", 'WARNING')
            
    def start_development_server(self, python_path):
        """Démarre le serveur de développement"""
        if self.environment == 'development':
            self.log("Démarrage du serveur de développement...")
            self.log("Serveur accessible sur http://127.0.0.1:8000")
            self.log("Utilisez Ctrl+C pour arrêter")
            self.run_command(f'"{python_path}" manage.py runserver')
            
    def deploy(self, run_tests=True, start_server=True):
        """Processus complet de déploiement"""
        try:
            self.log(f"Début du déploiement PTDL en mode {self.environment}")
            
            # Étapes de déploiement
            self.check_python_version()
            python_path, pip_path = self.setup_virtual_environment()
            self.install_dependencies(pip_path)
            self.setup_environment_file()
            self.setup_database(python_path)
            self.create_superuser(python_path)
            
            if run_tests:
                self.run_tests(python_path)
                
            self.log("✓ Déploiement terminé avec succès!")
            
            if self.environment == 'development':
                self.log("\n" + "="*60)
                self.log("INFORMATIONS DE CONNEXION:")
                self.log("URL: http://127.0.0.1:8000")
                self.log("Admin: admin / admin123")
                self.log("Chef d'équipe: mohamed.lead / test (mot de passe par défaut)")
                self.log("Développeur: alice.dev / test (mot de passe par défaut)")
                self.log("="*60 + "\n")
                
                if start_server:
                    self.start_development_server(python_path)
            else:
                self.log("Configuration de production terminée.")
                self.log("N'oubliez pas de:")
                self.log("1. Configurer votre serveur web (nginx/apache)")
                self.log("2. Configurer le serveur WSGI (gunicorn)")
                self.log("3. Mettre à jour le fichier .env avec vos vraies valeurs")
                self.log("4. Configurer les tâches Celery si nécessaire")
                
        except Exception as e:
            self.log(f"Erreur lors du déploiement: {e}", 'ERROR')
            sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description='Script de déploiement PTDL')
    parser.add_argument('--env', choices=['development', 'production'], 
                       default='development', help='Environnement de déploiement')
    parser.add_argument('--no-tests', action='store_true', 
                       help='Ignorer les tests')
    parser.add_argument('--no-server', action='store_true', 
                       help='Ne pas démarrer le serveur automatiquement')
    
    args = parser.parse_args()
    
    deployer = PTDLDeployer(args.env)
    deployer.deploy(
        run_tests=not args.no_tests,
        start_server=not args.no_server
    )

if __name__ == '__main__':
    main()
