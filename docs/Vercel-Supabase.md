# Démonstration Vercel et PostgreSQL Supabase

[Catalogue public](https://smart-recruit-ia.vercel.app/login) • [Scénario de soutenance](SOUTENANCE.md)

La table public.sr_demo_offers est indépendante du schéma privé smartrecruit. La migration infra/demo-offers.sql a déjà été appliquée. Sur une nouvelle base uniquement, exécuter cette transaction une fois puis adapter l’URL et la clé publiable du composant DemoOffers.tsx. Ne jamais y mettre de clé secrète ou service_role. Les rôles anon et authenticated ont uniquement SELECT sur cette table. La règle published_only protège le brouillon 99. La recherche par ville se fait dans le navigateur.

Exécuter python devops/verify_public.py pour tester le site et les quatre lignes, ou ajouter --db-only pour tester Supabase seul. Le test dépend du jeu de démonstration et doit être adapté si celui-ci change.

## Configuration du site

Importer le dépôt dans Vercel avec la racine `frontend`, le preset Vite et le build de vercel.json.
Sans `VITE_API_ORIGIN`, le site montre uniquement des offres fictives, sans formulaire ni appel métier.
Pour utiliser Spring, définir cette variable publique à l’origine HTTPS exacte de l’API, sans chemin ni slash final.
Configurer `APP_CORS_ALLOWED_ORIGINS` côté serveur avec l’origine exacte du site. Redéployer et tester la connexion et les CV avec des données fictives.

## Base

Exécuter une seule fois `infra/supabase.sql` dans le projet prévu. Garder ce schéma hors des schémas exposés par la Data API.
Pour le premier démarrage, créer côté administration un rôle LOGIN dédié `smartrecruit_app` sans privilège global, avec mot de passe aléatoire en coffre. Lui accorder USAGE et CREATE sur le seul schéma smartrecruit pour Flyway.
Activer `SPRING_PROFILES_ACTIVE=supabase` sur Java. Utiliser le Session pooler Supabase, port 5432.
Définir `SUPABASE_DB_HOST` (nom DNS du pooler), `SUPABASE_PROJECT_REF`, `SUPABASE_CA_FILE` (chemin absolu au certificat racine monté en lecture seule), `DB_PASSWORD` et `JWT_SECRET` côté serveur. Vérifier la chaîne TLS du pooler. Ne pas désactiver la validation.
Ne pas surcharger les propriétés Spring datasource par des variables SPRING_DATASOURCE_*.
Prévoir SMTP, un volume privé pour UPLOAD_DIR et un service Java persistant.
Le premier démarrage applique V1 et V2. Vérifier la table smartrecruit.smartrecruit_schema_history.
Ne placer aucun secret dans Vite ni dans Git. Cette démonstration ne valide pas le déploiement Kubernetes cloud.
