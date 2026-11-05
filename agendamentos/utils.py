import unicodedata

from django.contrib import messages


def plural(n, singular, plural=None):
    """ "1 reserva", "2 reservas" (sem o "reserva(s)"). Plural irregular: plural('horário já ocupado' ...)."""
    return f'{n} {singular if n == 1 else (plural or singular + "s")}'


def normalizar_texto(texto):
    """Minúsculas e sem acentos, para buscas como 'informatica' acharem 'Informática'"""
    return unicodedata.normalize('NFKD', str(texto)).encode('ascii', 'ignore').decode('ascii').lower().strip()


def exibir_erros_formulario(request, form):
    """Mostra os erros do formulário usando o rótulo do campo em vez do nome interno.
    Um erro repetido em vários campos (ex.: "Este campo é obrigatório.") aparece uma única vez."""
    rotulos_por_erro = {}
    for field, errors in form.errors.as_data().items():
        campo = form.fields.get(field)
        rotulo = (campo.label if campo and campo.label else field.replace('_', ' ').capitalize())
        for error in errors:
            texto = ' '.join(error.messages)
            if error.code == 'required':
                nome = getattr(form, 'nomes_mensagem', {}).get(field, str(rotulo).lower())
                texto = f'O campo {nome} é obrigatório.'
                rotulos_por_erro.setdefault(texto, []).append(None)
            else:
                rotulos_por_erro.setdefault(texto, []).append(None if field == '__all__' else rotulo)

    for texto, rotulos in rotulos_por_erro.items():
        if len(rotulos) == 1 and rotulos[0]:
            messages.error(request, f'{rotulos[0]}: {texto}')
        else:
            messages.error(request, texto)


def requisicao_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def celula_csv_segura(valor):
    """Texto que o Excel ou o Google Sheets leriam como fórmula (=, +, -, @, tabulação) ganha um
    apóstrofo na frente e aparece como texto. Evita que uma "aula" digitada como =HIPERLINK(...) rode."""
    texto = '' if valor is None else str(valor)
    return "'" + texto if texto[:1] in ('=', '+', '-', '@', '\t', '\r') else texto
