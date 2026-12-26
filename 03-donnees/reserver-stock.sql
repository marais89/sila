-- Fragment paramétré pour psycopg. Le nom de table est un identifiant SQL interne.
-- Contrôler les droits, la version, le pas et l'échéance en amont sous verrou.
-- Si une ligne manque, annuler toute la tentative multi-lot avant compensation.
UPDATE {lot}
   SET disponible = disponible - %(q)s
 WHERE id = %(id)s AND %(q)s > 0 AND disponible >= %(q)s
RETURNING disponible
