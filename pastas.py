"""Onde fica cada pasta. ROOT do servidor = <dados>/sistema; os álbuns revelados ficam ao lado, em <dados>/LABORATORIO."""
import os


def lab(root):
    return os.path.join(os.path.dirname(os.path.abspath(root)), 'LABORATORIO')
