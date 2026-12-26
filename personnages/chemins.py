"""Emplacements des fichiers. Tout est relatif à ce dossier : rien à régler après un clone."""

import os

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)


def _chemin(*parties):
    p = os.path.join(*parties)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def donnee(*nom):
    """modèles de base préparés, poids des os, têtes, formes calculées"""
    return _chemin(ICI, "donnees", *nom)


def image(*nom):
    """rendus finaux en grand format, sur fond transparent"""
    return _chemin(RACINE, "images", *nom)


def essai(*nom):
    """rendus de contrôle, non gardés dans le dépôt"""
    return _chemin(RACINE, "essais", *nom)


def source(*nom):
    """modèles d'origine de Quaternius (CC0)"""
    return _chemin(RACINE, "sources", "quaternius", *nom)


def monstre(*nom):
    """modèles d'origine des boss (auteurs et licences : sources/monstres/LICENCES.md)"""
    return _chemin(RACINE, "sources", "monstres", *nom)
