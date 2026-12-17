"""Onde fica cada pasta. ROOT do servidor = J.R.J_FOTO/SISTEMA; os álbuns revelados ficam ao lado, em J.R.J_FOTO/LABORATORIO."""
import os


def lab(root):
    return os.path.join(os.path.dirname(os.path.abspath(root)), 'LABORATORIO')
