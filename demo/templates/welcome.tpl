{% extends get_template('base.tpl', 'flexeval') %}
{% block content %}
<h1>Évaluation perceptive</h1>
<p>Vous allez enchaîner trois exercices dans une seule session. Chaque exercice comprend quatre questions.</p>
<ol>
    <li>Confort d’écoute</li>
    <li>Intelligibilité</li>
    <li>Fidélité à l’enregistrement de référence</li>
</ol>
<a href="{{ url_next }}">Commencer la session</a>
{% endblock %}
