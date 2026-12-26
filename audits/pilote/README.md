# #019 · Revue défensive du catalogue

Contrôle du pilote local fictif, 26 décembre 2026. Aucune transaction commerciale, publication réelle ou donnée personnelle. L’autorisation de vente par filière reste hors périmètre.

## Rejouer depuis la racine de sila-app

Utiliser le compte local propriétaire de l’installation et la base de test préparée pour le pilote. Le test ASGI ouvre le cycle de vie de l’application auprès de PostgreSQL, sans lancer un serveur HTTP public.

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m pytest -q -p no:cacheprovider --tb=line audits/pilote
& $v -B -m ruff check --no-cache audits/pilote
& $v -B -m pip check
& $v -B -m pip_audit --disable-pip --no-deps -r infra/local/requirements.txt --progress-spinner off
```

Le dernier contrôle transmet les noms et versions des dépendances publiques au service d’avis. Une indisponibilité, une version ignorée ou un avis non traité empêche de conclure. Une nouvelle révision du fichier de dépendances exige un nouveau contrôle.

## Inventaire et traçabilité

- Le 26 décembre à 01 h 42 (heure de Berlin), pip check n’a signalé aucune incohérence. pip-audit 2.10.1 a examiné les 60 versions déclarées, sans avis connu ni version ignorée. L’avertissement relatif aux empreintes exhaustives des distributions reste à traiter avant industrialisation.
- Empreinte SHA-256 du fichier de versions contrôlé : `3ecf28a33879168fdc0a27b27b1fe3e2ad3a0ed5e363a0ea53e77f69f5027b8e`. Le contrôle compare chaque version déclarée au module installé. L’inventaire exclut Windows, les binaires PostgreSQL, les extensions du navigateur et les distributions non déclarées.
- Le contrôle de secrets couvre les fichiers suivis de la base Git par le script CI et les nouvelles sources du pilote par `test_inventory.py`. Il recherche des motifs et noms de fichiers connus. Il ne garantit pas la détection exhaustive d’informations sensibles.
- Les six premières assertions ont échoué lorsque les fonctions de contrôle étaient vides. Les contrôles unitaires corrigés utilisent des champs privés fictifs, un diagnostic interne et la liste fermée des propriétés publiques. Les cas synthétiques ne démontrent pas à eux seuls la conformité du service.

## Résultats sur le pilote

Base Git `15f9d54` et sources du Sprint 1 en cours d’intégration. Le 26 décembre, Ruff est conforme et les **10 tests passent en 2,87 s**. Les trois familles de contrôles portent sur les détecteurs et le contrat, l’inventaire et les échanges ASGI avec PostgreSQL. Rejouer ces tests après intégration du lot complet.

| Échantillon | Observation |
|---|---|
| Liste et fiches | Quatre lots publics. Propriétés JSON conformes à la liste fermée. Les prix contiennent le net et le sous-total. Aucune propriété de plancher renvoyée. |
| Droits | La demande valide du contrat ACC-02 sans identité renvoie 403 et la liste reste identique. Les profils authentifiés simulés relèvent des essais du service d’accès. |
| Ressources privées | Les six lots non visibles et l’identifiant inconnu donnent un 404 uniforme sur l’API avant le contrôle de quantité. Le détail HTML est également indisponible. Une quantité de 13 sur un lot visible donne 422. |
| Rendu | FR et AR, sélection par langue HTTP et paramètre HTML, requêtes de fragments, ponctuation d’une recherche et rendu Jinja avec échappement automatique. Aucune présence des marqueurs privés testés. |
| En-têtes et traces | Sur cet échantillon, absence de cookie, `no-store`, `nosniff`, langue déclarée et variation correspondante. La politique HTML limite les scripts à la même origine et interdit l’encadrement. Aucun marqueur privé ni code du lot de la demande dans les journaux Python collectés au niveau INFO. |

La revue de code confirme que le rôle provient du contexte serveur. Les paramètres de recherche sont appliqués à une représentation publique en mémoire. La préparation SQL du jeu synthétique n’utilise aucun paramètre du visiteur. Le gabarit reçoit une projection explicite. La validation de l’interface complète, des scripts et des parcours au clavier doit accompagner la recette navigateur.

La vérification initiale des motifs de secrets a examiné 39 fichiers suivis sur la base de départ et les nouvelles sources des chemins du pilote. Aucun motif retenu n’a été observé. La présence d’un champ portant le nom d’un attribut métier dans les définitions du serveur est normale. Le contrôle de confidentialité vise les sorties publiques et les traces.

## Limites d’usage

Le serveur charge un instantané fictif horodaté, issu d’un schéma PostgreSQL annulé en sortie. Le rôle lecteur reçoit une vue technique interne nécessaire au calcul. Il n’est pas destiné aux clients. Le service vérifie le refus de lecture directe des tables de pièces, d’adresses, de comptes et d’offres sous ce rôle. Les droits du propriétaire de test demeurent nécessaires à la préparation des données. Ne pas réutiliser cette identité pour un service exposé.

Avant le passage aux données vivantes, revalider à chaque lecture les autorisations, les dates et les rappels. Tester un retrait avec invalidation des caches intermédiaires. Le contrôle ASGI inspecte la politique HTTP et les traces Python pendant le test. Il ne couvre ni un proxy distant ni les journaux d’une plateforme d’hébergement.
