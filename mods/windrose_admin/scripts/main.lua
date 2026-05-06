local MOD_NAME = "windrose_admin"

print("[" .. MOD_NAME .. "] Lua mod loaded")

-- Phase initiale:
-- ce script ne doit pas etre active tant que la stabilite de UE4SS seule
-- n'a pas ete validee sur le serveur de dev puis sur prod.
--
-- Quand le mod sera active plus tard, on commencera par un comportement
-- strictement passif avant tout hook ou toute action admin.
