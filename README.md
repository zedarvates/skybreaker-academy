# Skybreaker Academy

Un laboratoire Python pour vérifier si une suite de gestes peut devenir une macro à paramètres. La première expérience porte sur la multiplication de deux chiffres dans une calculatrice simulée.

Le programme dessine ses propres images en mémoire. Il fonctionne sans écran, sans souris, sans session graphique et sans modèle à télécharger. Il produit un bilan JSON. Aucun geste n’est envoyé au système.

## Essayer

Avec Python 3.11 ou 3.12 dans un environnement virtuel, depuis ce répertoire, exécutez les commandes suivantes.

```sh
python -m pip install -r requirements.txt
python -I -B test_academy.py -v
python -I -B academy.py --seed 42
```

La graine contrôle les permutations des boutons et le déplacement de la grille. [Exemple de sortie](example.json).

## Que mesure l’expérience ?

1. Six démonstrations couvrent les dix chiffres. Le simulateur vérifie les gestes et le résultat. Il conserve en mémoire les formes des touches avec plusieurs variantes de rendu.
2. En comparant les traces aux opérandes, le programme identifie deux positions variables et deux commandes fixes. Des démonstrations ambiguës ou incorrectes interrompent cette étape.
3. Il rejoue la routine sur les 94 autres couples ordonnés. La grille change de disposition, de thème, de position et d’échelle (100, 125 ou 150 %). Le détecteur voit uniquement les pixels. Le simulateur vérifie séparément chaque touche et le résultat.
4. Dix cas négatifs évaluent la capacité à refuser des touches absentes ou dupliquées. Un seul échec suffit à écarter la routine.

Le cas `6 × 3` et le cas `6 × 4` font partie des démonstrations. Les 94 autres couples testent la généralisation sur le même moteur de rendu. Ces mesures ne prédisent pas la précision dans une application réelle.

## Utilisation par un assistant

Le champ `candidate` indique si le bilan mérite un examen. Le champ `autoAct` vaut toujours `false`. Les étapes sont descriptives. Un assistant peut par exemple afficher les compteurs de réussite et de refus. Validez le format et les bornes du JSON avant affichage. Ne transformez jamais son contenu en commandes.

L’appel Python `run(seed, teacher=None)` accepte aussi un adaptateur local de confiance. Il reçoit deux images RGBA synthétiques, un historique simulé et une consigne pour la touche 6. Une proposition de déplacement ou de clic doit désigner la bonne touche et interdire toute action automatique. Sinon, le simulateur utilise sa démonstration de référence. Le score final mesure la routine. Consultez séparément `teacher` pour savoir si la proposition a servi.

Ce dépôt autonome contient le simulateur et ses tests. L’intégration BelliumRoom, les assistants graphiques et les poids de modèles restent séparés. Le programme réapprend sa routine à chaque lancement. Il ne modifie aucun poids de modèle et n’installe aucune tâche de fond.
