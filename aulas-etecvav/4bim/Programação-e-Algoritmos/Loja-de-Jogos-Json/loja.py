import json
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime

ARQUIVO = Path(__file__).with_name('loja.json')
CUPOM = 'jogo_galapagos'
DESCONTO = Decimal('0.30')
CENTAVO = Decimal('0.01')


def carregar():
    with ARQUIVO.open('r', encoding='utf-8') as arquivo:
        return json.load(arquivo)


def salvar():
    with ARQUIVO.open('w', encoding='utf-8') as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=4)


def dinheiro(valor):
    valor = Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    return 'R$ ' + f'{valor:.2f}'.replace('.', ',')


def titulo(texto):
    print('\n' + '=' * 42)
    print(texto)
    print('=' * 42)


def buscar_id(id_jogo):
    return next((j for j in dados['jogos'] if j['id'] == id_jogo), None)


def exibir_jogos(jogos):
    if not jogos:
        print('Nenhum jogo encontrado.')
        return
    for jogo in jogos:
        status = ' [Comprado]' if jogo['id'] in dados['biblioteca'] else ''
        print(f"{jogo['id']:2} - {jogo['nome']} | {dinheiro(jogo['preco'])}{status}")


def selecionar(jogos):
    if not jogos:
        return None
    opcao = input('\nDigite o ID do jogo (0 para voltar): ').strip()
    if opcao == '0':
        return None
    if opcao.isdigit():
        jogo = next((j for j in jogos if j['id'] == int(opcao)), None)
        if jogo:
            return jogo
    print('ID inválido.')
    return None


def adicionar_carrinho(jogo):
    id_jogo = jogo['id']
    if id_jogo in dados['biblioteca']:
        print('Você já possui esse jogo.')
    elif id_jogo in dados['carrinho']:
        print('Esse jogo já está no carrinho.')
    else:
        dados['carrinho'].append(id_jogo)
        salvar()
        print('Jogo adicionado ao carrinho!')


def adicionar_desejos(jogo):
    id_jogo = jogo['id']
    if id_jogo in dados['biblioteca']:
        print('Você já possui esse jogo.')
    elif id_jogo in dados['desejos']:
        print('Esse jogo já está na lista de desejos.')
    else:
        dados['desejos'].append(id_jogo)
        salvar()
        print('Jogo adicionado à lista de desejos!')


def calcular_total(ids, aplicar_cupom=False):
    subtotal = sum((Decimal(str(buscar_id(i)['preco'])) for i in ids), Decimal('0'))
    desconto = (subtotal * DESCONTO).quantize(CENTAVO, rounding=ROUND_HALF_UP) if aplicar_cupom else Decimal('0')
    return subtotal, desconto, subtotal - desconto


def comprar(ids):
    ids = [i for i in dict.fromkeys(ids) if i not in dados['biblioteca']]
    if not ids:
        print('Não há jogos disponíveis para comprar.')
        return
    titulo('FINALIZAR COMPRA')
    exibir_jogos([buscar_id(i) for i in ids])
    cupom_ativo = dados['cupom'] == CUPOM
    subtotal, desconto, total = calcular_total(ids, cupom_ativo)
    print('Subtotal:', dinheiro(subtotal))
    print('Desconto:', dinheiro(desconto))
    print('Total:', dinheiro(total))
    if input('Confirmar compra? (s/n): ').strip().lower() != 's':
        print('Compra cancelada.')
        return
    dados['historico'].append({
        'data': datetime.now().isoformat(timespec='seconds'),
        'jogos': [dict(buscar_id(i)) for i in ids],
        'subtotal': float(subtotal),
        'desconto': float(desconto),
        'total': float(total),
        'cupom': CUPOM if cupom_ativo else None
    })
    for i in ids:
        dados['biblioteca'].append(i)
        if i in dados['carrinho']:
            dados['carrinho'].remove(i)
        if i in dados['desejos']:
            dados['desejos'].remove(i)
    dados['cupom'] = None
    salvar()
    print('Compra realizada! Os jogos estão na sua biblioteca.')


def menu_jogo(jogo):
    while True:
        titulo(jogo['nome'])
        print('Preço:', dinheiro(jogo['preco']))
        if jogo['id'] in dados['biblioteca']:
            print('Você já possui esse jogo.')
            return
        print('1 - Adicionar ao carrinho')
        print('2 - Adicionar à lista de desejos')
        print('3 - Comprar agora')
        print('0 - Voltar')
        opcao = input('Escolha: ').strip()
        if opcao == '1':
            adicionar_carrinho(jogo)
        elif opcao == '2':
            adicionar_desejos(jogo)
        elif opcao == '3':
            comprar([jogo['id']])
        elif opcao == '0':
            return
        else:
            print('Opção inválida.')


def procurar_jogo():
    titulo('PROCURAR JOGO')
    termo = input('Nome ou parte do nome (0 para voltar): ').strip().casefold()
    if termo == '0':
        return
    jogos = [j for j in dados['jogos'] if termo in j['nome'].casefold()]
    exibir_jogos(jogos)
    jogo = selecionar(jogos)
    if jogo:
        menu_jogo(jogo)


def catalogo():
    titulo('CATÁLOGO DE JOGOS')
    exibir_jogos(dados['jogos'])
    jogo = selecionar(dados['jogos'])
    if jogo:
        menu_jogo(jogo)


def cadastrar_jogo():
    titulo('CADASTRAR JOGO')
    nome = input('Nome do jogo (0 para cancelar): ').strip()
    if nome == '0':
        return
    if not nome:
        print('O nome não pode ficar vazio.')
        return
    if any(j['nome'].casefold() == nome.casefold() for j in dados['jogos']):
        print('Esse jogo já está cadastrado.')
        return
    while True:
        try:
            preco = Decimal(input('Preço em reais (ex: 49,90): ').strip().replace(',', '.'))
            if not preco.is_finite() or preco < 0 or preco > Decimal('999999.99'):
                raise ValueError
            preco = preco.quantize(CENTAVO, rounding=ROUND_HALF_UP)
            break
        except (InvalidOperation, ValueError):
            print('Digite um preço válido, de 0 até 999999,99.')
    id_jogo = max((j['id'] for j in dados['jogos']), default=0) + 1
    dados['jogos'].append({'id': id_jogo, 'nome': nome, 'preco': float(preco)})
    salvar()
    print('Jogo cadastrado com sucesso!')


def usar_cupom():
    codigo = input('Digite o cupom: ').strip().lower()
    if codigo == CUPOM:
        dados['cupom'] = CUPOM
        salvar()
        print('Cupom aplicado! 30% de desconto na próxima compra.')
    else:
        print('Cupom inválido.')


def menu_carrinho():
    while True:
        titulo('CARRINHO DE COMPRAS')
        jogos = [buscar_id(i) for i in dados['carrinho']]
        exibir_jogos(jogos)
        subtotal, desconto, total = calcular_total(dados['carrinho'], dados['cupom'] == CUPOM)
        print('\nSubtotal:', dinheiro(subtotal))
        print('Desconto:', dinheiro(desconto))
        print('Total:', dinheiro(total))
        print('Cupom:', dados['cupom'] or 'Nenhum')
        print('\n1 - Comprar todos os jogos')
        print('2 - Continuar comprando (procurar jogo)')
        print('3 - Usar cupom')
        print('4 - Remover jogo do carrinho')
        print('5 - Limpar carrinho')
        print('6 - Remover cupom')
        print('0 - Voltar ao menu principal')
        opcao = input('Escolha: ').strip()
        if opcao == '1':
            comprar(dados['carrinho'])
        elif opcao == '2':
            procurar_jogo()
        elif opcao == '3':
            usar_cupom()
        elif opcao == '4':
            jogo = selecionar(jogos)
            if jogo:
                dados['carrinho'].remove(jogo['id'])
                salvar()
                print('Jogo removido.')
        elif opcao == '5':
            if input('Limpar carrinho? (s/n): ').strip().lower() == 's':
                dados['carrinho'].clear()
                salvar()
        elif opcao == '6':
            dados['cupom'] = None
            salvar()
            print('Cupom removido.')
        elif opcao == '0':
            return
        else:
            print('Opção inválida.')


def menu_desejos():
    while True:
        titulo('LISTA DE DESEJOS')
        jogos = [buscar_id(i) for i in dados['desejos']]
        exibir_jogos(jogos)
        print('\n1 - Adicionar jogo ao carrinho')
        print('2 - Remover jogo da lista')
        print('3 - Procurar novos jogos')
        print('0 - Voltar')
        opcao = input('Escolha: ').strip()
        if opcao in ('1', '2'):
            jogo = selecionar(jogos)
            if jogo:
                if opcao == '1':
                    adicionar_carrinho(jogo)
                else:
                    dados['desejos'].remove(jogo['id'])
                    salvar()
                    print('Jogo removido da lista.')
        elif opcao == '3':
            procurar_jogo()
        elif opcao == '0':
            return
        else:
            print('Opção inválida.')


def biblioteca():
    titulo('MINHA BIBLIOTECA')
    exibir_jogos([buscar_id(i) for i in dados['biblioteca']])
    input('\nPressione Enter para voltar.')


def historico():
    titulo('HISTÓRICO DE COMPRAS')
    if not dados['historico']:
        print('Nenhuma compra realizada.')
    for compra in dados['historico']:
        print('\nData:', compra['data'].replace('T', ' '))
        for jogo in compra['jogos']:
            print('-', jogo['nome'])
        print('Desconto:', dinheiro(compra['desconto']))
        print('Total pago:', dinheiro(compra['total']))
    input('\nPressione Enter para voltar.')


def menu_principal():
    while True:
        titulo('GALAPAGOS GAMES - LOJA DE JOGOS')
        print(f"1 - Ver carrinho ({len(dados['carrinho'])})")
        print('2 - Procurar jogo')
        print('3 - Cadastrar jogo')
        print('4 - Ver todos os jogos')
        print('5 - Lista de desejos')
        print('6 - Minha biblioteca')
        print('7 - Histórico de compras')
        print('0 - Sair')
        opcao = input('Escolha: ').strip()
        if opcao == '1':
            menu_carrinho()
        elif opcao == '2':
            procurar_jogo()
        elif opcao == '3':
            cadastrar_jogo()
        elif opcao == '4':
            catalogo()
        elif opcao == '5':
            menu_desejos()
        elif opcao == '6':
            biblioteca()
        elif opcao == '7':
            historico()
        elif opcao == '0':
            print('Obrigado por visitar a Galapagos Games!')
            break
        else:
            print('Opção inválida.')


if __name__ == '__main__':
    try:
        dados = carregar()
    except (OSError, json.JSONDecodeError) as erro:
        print('Não foi possível abrir loja.json:', erro)
    else:
        try:
            menu_principal()
        except (KeyboardInterrupt, EOFError):
            print('\nLoja encerrada.')
# ------------------------------------------------------#
#                Declaração de uso de IA                #
# - Qual ferramenta foi utilizada : CODEX OPEN IA       #
# - Em qual etapa ou parte do trabalho foi utilizada:   #
# - Analise do codigo, correção de erros, ideias        #
# - Para qual finalidade foi utilizada: Aprender a usar #
# - Json, ajudar a interpretar codigos, organizar codigo#
# - Como o grupo verificou ou validou o resultado:      #
# - Testando o codigo e vendo se as ideias da IA batiam #
# - com a ideia proposta no programa                    #
#-------------------------------------------------------#
