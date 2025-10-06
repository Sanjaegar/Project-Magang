from flask import Blueprint, request, render_template
from .home_view import login_required

delimiter_bp = Blueprint('delimiter', __name__)

@delimiter_bp.route('/delimiter-tool', methods=['GET', 'POST'])
@login_required 
def delimiter_tool():
    """Halaman untuk alat delimiter."""
    symbol_list = list("~!@#$%^&*()_+-={}[]:\";',./<>?\|")

    context = {
        'processed_query': '',
        'original_query': '',
        'selected_delimiter': '',
        'selected_symbol': '',
        'active_page': 'delimiter',
        'symbol_list': symbol_list
    }

    if request.method == 'POST':
        action = request.form.get('action')
        original_text = request.form.get('query_input', '')
        context['original_query'] = original_text
        context['selected_delimiter'] = request.form.get('delimiter_choice', '')
        context['selected_symbol'] = request.form.get('symbol_choice', '')

        if original_text:
            if '\n' in original_text.strip():
                words = [line for line in original_text.strip().splitlines() if line]
            else:
                words = original_text.split()
            separator = context['selected_delimiter'] or context['selected_symbol']
            if separator == 'newline':
                join_char = '\n'
            elif separator:
                join_char = separator
            else:
                join_char = ', '

            if action == 'process_delimiter':
                context['processed_query'] = join_char.join(words)
            
            elif action == 'add_double_quotes':
                processed_words = [f'"{word}"' for word in words]
                context['processed_query'] = join_char.join(processed_words)
            
            elif action == 'add_single_quotes':
                processed_words = [f"'{word}'" for word in words]
                context['processed_query'] = join_char.join(processed_words)
            else:
                context['processed_query'] = original_text

    return render_template('delimiter_tool.html', **context)
