# K3s sur une VM OCI A1

Le plan crée un réseau isolé et une VM ARM Ubuntu avec un disque de démarrage de 50 Go. Seuls HTTP et HTTPS sont publics. Le port SSH est limité à une IPv4 /32. L’API Kubernetes reste accessible par SSH. Aucun service de base de données ni répartiteur OCI supplémentaire.

## Avant de créer la VM

1. Vérifier dans la console OCI la région principale, la disponibilité A1, les ressources déjà utilisées et le coût estimé nul. Réserver le plan à un compte gratuit disposant de 2 OCPU A1, 12 Go de RAM et 50 Go de stockage encore disponibles. Vérifier les quotas de trafic et les autres ressources du compte. Oracle peut récupérer une VM inactive.
2. Ouvrir une session temporaire avec `oci session authenticate --profile-name SMARTRECRUIT --region REGION`. Les clés privées et le jeton restent hors du dépôt.
3. Dans ce dossier, fournir via TF_VAR_* les paramètres de provider.tf. Choisir une image officielle Ubuntu ARM compatible avec VM.Standard.A1.Flex. Fournir uniquement la clé publique SSH dans public_key.
4. Exécuter `terraform init`, `terraform validate`, `terraform test` puis `terraform plan`. Les tests utilisent un fournisseur simulé. Le plan ne vérifie ni le solde du compte ni les tarifs. L’état OCI est local, à conserver hors Git. Le verrouillage distant du projet AWS est indépendant.
5. Après validation du budget et de la cible, appliquer le plan puis utiliser infra/ansible/site.yml avec l’utilisateur ubuntu. Vérifier aussi le pare-feu de la VM et le routage vers Traefik. La protection prevent_destroy empêche un remplacement involontaire du disque.

## Mise en service

Le déploiement de production requiert des images ARM64 construites à partir du JAR et du frontend testés, un DNS, un certificat valide, le compte SMTP et un accès en lecture au registre privé. Utiliser IMAGE_ARCH=arm64 avec devops/release.sh pour sélectionner les tags sha-<commit>-arm64 après la livraison des deux architectures sur main. Le chart utilise son propre PostgreSQL persistant par défaut et ne migre aucune donnée Supabase.

Définir `VERCEL_ORIGIN=https://smart-recruit-ia.vercel.app` pour devops/release.sh. Contrôler /api/health, le prévol OPTIONS depuis Vercel, la persistance des volumes et le renouvellement TLS avant de définir VITE_API_ORIGIN. Garder le mode démo tant que l’API complète est indisponible.
