"""Entrada común de verificación para la entrega documental vigente."""
from verificar_srs_sad import verify as verify_requirements_and_architecture
from verificar_entrega import verify, package


if __name__ == '__main__':
    verify_requirements_and_architecture()
    package(verify())
