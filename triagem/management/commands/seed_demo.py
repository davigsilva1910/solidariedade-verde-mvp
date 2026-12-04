from datetime import timedelta
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone
from triagem.models import Beneficiario, LoteAlimento


class Command(BaseCommand):
    help = 'Popula o banco de dados com usuários e registros fictícios para demonstração do MVP.'

    def handle(self, *args, **options):
        coord_group, _ = Group.objects.get_or_create(name='COORDENACAO')
        vol_group, _ = Group.objects.get_or_create(name='VOLUNTARIO')

        mariana, created = User.objects.get_or_create(
            username='mariana.almeida',
            defaults={'first_name': 'Mariana', 'last_name': 'Almeida', 'email': 'triagem@solidariedadeverde.org.br'}
        )
        mariana.set_password('Teste@2026')
        mariana.save()
        mariana.groups.add(coord_group)

        carlos, _ = User.objects.get_or_create(
            username='carlos.mendes',
            defaults={'first_name': 'Carlos', 'last_name': 'Mendes', 'email': 'voluntario@solidariedadeverde.org.br'}
        )
        carlos.set_password('Teste@2026')
        carlos.save()
        carlos.groups.add(vol_group)

        Beneficiario.objects.get_or_create(
            cpf='12345678900',
            defaults={'nome_responsavel': 'Ana Paula Ferreira', 'membros_familia': 4, 'ativo': True}
        )
        Beneficiario.objects.get_or_create(
            cpf='98765432111',
            defaults={'nome_responsavel': 'Roberto Lima', 'membros_familia': 3, 'ativo': True}
        )

        hoje = timezone.localdate()
        LoteAlimento.objects.get_or_create(
            nome_item='Arroz Tipo 1 (5kg)',
            data_validade=hoje + timedelta(days=6),
            defaults={'unidade_medida': 'un.', 'quantidade_disponivel': 42}
        )
        LoteAlimento.objects.get_or_create(
            nome_item='Feijão Carioca (1kg)',
            data_validade=hoje + timedelta(days=18),
            defaults={'unidade_medida': 'un.', 'quantidade_disponivel': 65}
        )

        self.stdout.write(self.style.SUCCESS('Dados fictícios do Solidariedade Verde carregados com sucesso!'))
