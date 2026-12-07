```text
1.1) - Définitions


1) 
Une série temporelle ou série chronique, est un ensemble de données quantitative indexées par le temps. 

2)
Une série temporelle est une suite d'observations chiffrées Yt(y1,y2,...,yt), ordonnée en fonction du temps.

1.2) - présentation d'une série chronologique.

Il existe deux façon de présenter une série chronologique :

* Présentation linéaire.

C'est le tableau.

* Présentation matricielle.

Dans la présentation matricielle, deux nouveaux paramètres seront intégrés.

Qui sont : 
P : la période ( jour  = 365, semaine = 48 , moi = 12, trimestre = 4, semestre = 2,...) 
N : la durée ( année, heure )



La représentation matricielle est appelé, tableau de buys-ballot

Exemple : transformer les données de l'exercice précédent à l'aide du tableau de B2.













NB: il convient de retenir que : une série chronologique est constitué d'une tendance(f(t)) d'une saisonnalité (s°t) et d'une erreur(£°t)
 



La détermination de la tendance se fait de deux manières :

- par mco, 
- par lissage.


Chapitre 2:  ajustement linéaire .

Dans cette partie du cours, il sera question d'estimer la tendance par ajustement linéaire, en utilisant la méthode de MCO.


*. Définition de la tendance ( le Trend )

Le trend ou la tendance traduit l'évolution global de la série chronologique sur le long terme.

Le Trend présent généralement trois aspects qui sont :
- Croissant 
- décroissant
- constant.

*.. détermination de la tendance : 

Considérons la série chronologique suivante : 



Considérons les points M°t(t,y°t)

tEnEN*

Repr.

Déterminé une droite d'ajustement du nuage de points, consiste à trouver une droite qui semble plus proche de l'ensemble de points.

La droite qui ajustement au mieux l'ensemble des points du nuage, est celle qui minimise les écarts où le erreur 

Problème d'optimisation :
La droite qui ajuste au mieux le nuage de points, est une droite qui a pour équation 

Y~°t=at+b(l'estimation de la vraie valeur)

a= var()/cov()

Soit y°t la vraie valeur de M(t,y°t)

La détermination de à et b, se fait en résolvant le problème d'optimisation suivant.
 
Min=sum((£°t)^2)[t=1-n][SC a,b],
- dériver 
* Par rapport à a, et b.
*Résoudre le système d'équitation.


T|=1/n.sum(t)[t=1-n]=1+n/2
De même pour y°t|
```
