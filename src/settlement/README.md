# Sprint 3 · Cycle de paiement fictif

Le pilote s’exécute en Python dans un schéma temporaire de PostgreSQL, sur la base locale sila_test. Aucune connexion à un établissement et aucun mouvement bancaire. Les comptes et événements sont synthétiques. Cette démonstration est indépendante du serveur de devis du sprint 2 et réutilise son moteur de calcul et d’exécution.

## Rejouer depuis sila-app

Avec PostgreSQL local actif, lancer dans PowerShell

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m src.settlement.demo
& $v -B -m pytest -q -p no:cacheprovider src/funding src/reserve src/settlement
```

Le scénario crédite 300,000 TND par carte pour l’acheteur et 15,000 TND par virement pour le vendeur A. Chaque notification est rejouée. La quantité est de 100 kg. Le schéma est supprimé à la fin de la démonstration.

| Moment | Acheteur libre | Vendeur A libre | Transporteur | Réserve acheteur | Garantie vendeur |
|---|---:|---:|---:|---:|---:|
| Réception et facture | 47,000 | 0,000 | 0,000 | 253,000 | 15,000 |
| Confirmation et rejeu | 47,000 | 250,000 | 18,000 | 0,000 | 0,000 |

Le solde final du vendeur comprend 235,000 TND de marchandise et ses 15,000 TND de garantie restitués. Le transporteur reçoit l’aller. La réception ouvre la facture privée. L’acheteur confirme séparément la conformité et autorise la demande de versement. Tant que le partenaire fictif ne répond pas, les réserves restent bloquées. Un litige bloque uniquement la ligne concernée.

## Portée

Le registre d’identité, la source des événements et le partenaire sont internes au processus de test. La facture est une représentation de démonstration. Les règles et les preuves encore nécessaires à l’ouverture figurent dans [le contrat de simulation](../../decisions/partenaire/simulation-v1.md) et [le registre des circuits](../../decisions/circuits/ouverture.md).
