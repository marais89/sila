# Prix indicatif hors transport · #016

La fonction `src.pricing.quote` reçoit une quantité entière, la disponibilité, le pas et les paramètres internes de l’offre. Les prix sont en millimes et les remises en points de base. Les paliers sont des couples (seuil, remise) triés strictement par seuil et remise. Seul le plus haut palier atteint s’applique.

Le calcul arrondit le prix unitaire au millime le plus proche, demi-millime vers le haut, puis applique le plancher et le minimum d’un millime. Il renvoie uniquement le prix net unitaire et le sous-total. Il ne consulte ni ne modifie le stock. Vérifier la disponibilité sur une lecture cohérente au moment de l’appel.

Exemple de contrôle depuis la racine du dépôt :

    infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider src/pricing tests/pilot -k "pricing or PRX_01_domain"

Pour A, 100 kg donnent 2 350 millimes par kg et 235 000 millimes hors port. Les quantités 0, 13 et 210 sont refusées. Pour l’huile, le pas est exprimé en litres, sans conversion de poids. L’API devra traduire InvalidQuantity en 422 sans exposer la configuration privée.
