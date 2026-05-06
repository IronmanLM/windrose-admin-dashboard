# Rollout UE4SS sur Windrose

## Objectif

Installer `UE4SS` d'abord sur le serveur de dev, sans activer de mod metier, afin de verifier que le serveur reste stable avant toute experimentation Lua.

## Principe de rollout

1. installer `UE4SS` sur dev ;
2. laisser `mods.txt` sans mod actif ;
3. verifier que le serveur demarre, tourne normalement et ecrit son log `UE4SS.log` ;
4. observer la stabilite pendant une fenetre de test ;
5. seulement ensuite reproduire l'installation sur prod ;
6. garder toujours la logique Lua inactive tant que la base `UE4SS` n'est pas consideree comme stable.

## Reference officielle

La documentation officielle `UE4SS` indique que pour le developpement il faut preferer le package `zDEV-UE4SS_v{version}` a copier dans le `game executable directory`, et que l'on peut verifier le fonctionnement via `UE4SS.log` ou la console de debug.

Sources :

- [Installation guide](https://docs.ue4ss.com/installation-guide)
- [Dev installation guide](https://docs.ue4ss.com/dev/installation-guide.html)
- [Creating a Lua mod](https://docs.ue4ss.com/dev/guides/creating-a-lua-mod.html)

## Procedure dev

### 1. Identifier le bon dossier cible

`UE4SS` doit etre copie dans le dossier qui contient le vrai binaire du jeu, pas seulement le wrapper de lancement.

Exemple de cible attendue :

- dossier contenant l'executable serveur principal ;
- futur emplacement de `UE4SS.dll`, `dwmapi.dll`, `UE4SS-settings.ini`, `Mods/`, `mods.txt`.

### 2. Installer le package dev

Utiliser la version `zDEV-UE4SS` afin d'avoir les outils de dev et des logs plus utiles.

### 3. Neutraliser tout mod

Creer ou verifier `Mods/mods.txt` avec uniquement des mods desactives. Exemple minimal :

```text
windrose_admin : 0
```

Le dossier du mod peut exister, mais il ne doit pas etre charge pendant cette phase.

### 4. Premier demarrage

Verifier :

- le serveur demarre ;
- `UE4SS.log` est cree ;
- aucune boucle de crash n'apparait ;
- pas de degradation evidente au boot ;
- pas d'erreurs critique `UE4SS` dans le log.

### 5. Fenetre d'observation dev

Faire tourner le serveur dans les conditions habituelles de dev :

- demarrage a froid ;
- redemarrage ;
- connexion de joueurs de test ;
- activite standard sur une plage suffisante pour voir les regressions.

## Gate avant prod

Ne pas installer sur prod tant que dev n'a pas valide :

- zero crash attribuable a `UE4SS` ;
- zero corruption de sauvegarde observee ;
- demarrage et arret inchanges ;
- pas d'erreur critique repetee dans `UE4SS.log` ;
- procedure de rollback testee.

## Procedure prod

Quand dev est stable :

1. sauvegarder les fichiers serveur cibles ;
2. copier la meme base `UE4SS` sur prod ;
3. garder `mods.txt` sans mod actif ;
4. refaire les verifications de boot et de logs ;
5. observer prod avant d'activer toute logique Lua.

## Rollback

Si probleme :

1. arreter le serveur ;
2. retirer les fichiers `UE4SS` ajoutes ;
3. restaurer la sauvegarde du dossier binaire si necessaire ;
4. redemarrer le serveur sans `UE4SS` ;
5. conserver les logs pour analyse.

## Etape suivante apres validation

Une fois `UE4SS` valide sur dev et prod, on pourra activer un premier mod Lua strictement passif :

- journalisation de chargement ;
- aucun hook gameplay ;
- aucune ecriture en base ;
- aucune teleportation ;
- aucun patch de personnage.
