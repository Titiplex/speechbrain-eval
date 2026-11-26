{% extends get_template('base.tpl', 'flexeval') %}
{% block content %}
{% include get_template('_navigation.tpl', 'mod/stats') %}
<h1>{{ get_variable('report_title') }}</h1>
{% set names = {'comfort': 'Confort', 'intelligibility': 'Intelligibilité', 'background': 'Fond sonore',
                'prosody': 'Mélodie et rythme', 'voice': 'Timbre et niveau', 'overall': 'Fidélité globale'} %}
{% for title, result in get_variable('results').items() %}
<section class="panel">
    <h2>{{ title }}</h2>
    {% if not result.choices and not result.ratings and not result.transcriptions %}
    <p>Aucune réponse enregistrée.</p>
    {% endif %}
    {% if result.choices %}
    <table class="table">
        <thead><tr><th>Corpus</th><th>Dimension</th><th>Sys1</th><th>Sys2</th><th>Égalité</th><th>Impossible à juger</th></tr></thead>
        <tbody>
        {% for row in result.choices %}
        <tr><td>{{ row.corpus | e }}</td><td>{{ names.get(row.dimension, row.dimension) | e }}</td>
            {% for choice in ['sys1', 'sys2', 'tie', 'unjudgeable'] %}
            <td>{{ row.counts[choice] }}</td>
            {% endfor %}
        </tr>
        {% endfor %}
        </tbody>
    </table>
    {% endif %}
    {% if result.ratings %}
    <h3>Facilité de compréhension sur 5</h3>
    <ul>{% for row in result.ratings %}
        <li>{{ row.corpus | e }} / {{ row.system | e }} — {{ '%.2f' | format(row.mean) }} ({{ row.n }} notes)</li>
    {% endfor %}</ul>
    {% endif %}
    {% if result.transcriptions %}
    <h3>Transcriptions à examiner</h3>
    <table class="table">
        <thead><tr><th>Participant</th><th>Index CSV (à partir de 0)</th><th>Système</th><th>Réponse</th></tr></thead>
        <tbody>{% for row in result.transcriptions %}
        <tr><td>{{ row.participant | e }}</td><td>{{ row.line | e }}</td><td>{{ row.system | e }}</td><td>{{ row.text | e }}</td></tr>
        {% endfor %}</tbody>
    </table>
    {% endif %}
</section>
{% endfor %}
{% endblock %}
