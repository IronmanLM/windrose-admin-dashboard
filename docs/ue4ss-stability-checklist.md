# Checklist stabilite UE4SS

## Avant installation dev

- sauvegarde du dossier binaire serveur
- copie des logs de reference avant changement
- fenetre de test definie
- procedure de rollback prete

## Apres installation dev

- `UE4SS.log` cree
- serveur demarre normalement
- serveur s'arrete normalement
- aucun crash immediat
- aucune erreur critique repetee dans les logs
- aucun symptome de corruption de sauvegarde visible
- performances de demarrage proches du comportement initial

## Pendant observation dev

- connexions joueurs de test OK
- redemarrage serveur OK
- activite serveur standard OK
- aucun comportement etrange cote admin
- aucun freeze ou crash aleatoire attribuable a `UE4SS`

## Gate avant prod

- validation dev documentee
- rollback dev compris et reproductible
- meme package `UE4SS` retenu pour prod
- aucun mod Lua actif

## Apres installation prod

- `UE4SS.log` cree en prod
- boot prod OK
- surveillance renforcee apres mise en place
- aucun mod actif tant que la base runtime n'est pas jugee fiable
