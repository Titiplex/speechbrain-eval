{% extends get_template('base.tpl', 'flexeval') %}
{% block content %}
<p class="eyebrow">{{ get_variable('progress_label') }}</p>
<h1>{{ get_variable('subtitle') }}</h1>
<div class="panel">
    <p>{{ get_variable('instructions') }}</p>
    <p class="muted">Prenez quelques secondes pour lire la consigne. Reprenez quand vous êtes prêt·e.</p>
    <div class="actions"><a class="button btn-primary" href="{{ url_next }}">Commencer les quatre questions</a></div>
</div>
{% endblock %}
