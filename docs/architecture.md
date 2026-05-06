# Architecture Windrose Admin Dashboard

## But

Construire un dashboard web qui reste stable meme si la partie modding Windrose evolue.

## Flux cibles

### Phase 0 - installation sans logique mod

- `UE4SS` est installe sur le serveur de dev ;
- aucun mod Lua n'est active dans `mods.txt` ;
- on valide uniquement le chargement de la couche runtime et la creation des logs ;
- si la stabilite est bonne, on reproduit la base sur prod.

### 1. Lecture des membres et des personnages

- source principale a viser : donnees serveur / base RocksDB ;
- l'API backend transforme ces donnees en objets simples pour l'UI ;
- l'UI ne connait jamais le format natif Windrose.

### 2. Modification de caracteristiques

- l'UI envoie une demande d'edition ;
- l'API la valide ;
- la couche serveur l'ecrit soit dans la base, soit dans une commande admin ;
- le mod runtime applique la modification si Windrose exige une execution en memoire.

### 3. Teleport

- l'UI cree une commande ;
- l'API la pousse dans une file ;
- le mod `UE4SS/Lua` consomme la commande ;
- le mod execute l'action en jeu puis journalise le resultat.

### 4. Logs

- source initiale : fichier mock ou log de test ;
- source cible : `R5.log`, logs du mod, logs des commandes admin.

## Pourquoi separer API et mod

- le dashboard web peut etre developpe sans toucher au serveur ;
- le mod reste petit, centre sur l'execution en jeu ;
- les tests fonctionnels de l'UI et de l'API peuvent avancer avant le reverse engineering Windrose.

## Adaptateurs prevus

- `JsonCharacterStore`
  pour le dev local et les demos.
- `RocksDbCharacterStore`
  pour la lecture reelle des donnees joueur.
- `MockGameAdminGateway`
  pour prototyper les actions admin sans serveur.
- `QueueFileGameAdminGateway`
  pour produire une file exploitable par le mod.

## Points a valider pendant la phase 2

- emplacement exact des donnees joueur dans RocksDB ;
- format des cles/valeurs ;
- meilleure librairie d'acces RocksDB cote backend ;
- classes et hooks Windrose disponibles via `UE4SS` ;
- mecanisme d'IPC le plus fiable entre dashboard et mod.
