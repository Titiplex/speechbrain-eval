{% extends get_template('base.tpl', 'flexeval') %}
{% block content %}
{% set trial = get_variable('trial') %}
{% set audio = get_variable('audio') %}
<p class="eyebrow">Question {{ get_variable('step') }} sur {{ get_variable('max_steps') }}</p>
<h1>{{ get_variable('subtitle') }}</h1>
{% if trial.corpus == 'demo' %}
<p class="notice">Essai de démonstration sur des phrases synthétiques.</p>
{% endif %}
{% if get_variable('missing_audio') %}
<p class="notice" role="alert">Un fichier audio manque pour cet essai. Réessayez après avoir contacté la personne responsable.</p>
{% else %}
<form id="campaign-trial" action="./save" method="post" class="form-example">
    <input type="hidden" name="trial_token" value="{{ get_variable('trial_token') | e }}">
    <div class="grid">
        {% for key, label, source, mime in audio %}
        <section class="audio-card">
            <h2 id="audio-{{ key }}">{{ label }}</h2>
            {% if trial.response == 'transcription' %}
            <button id="play-once" type="button" aria-labelledby="play-once audio-{{ key }}">Écouter l’extrait</button>
            <p id="once-status" role="status">L’extrait est joué une seule fois.</p>
            {% endif %}
            <audio aria-labelledby="audio-{{ key }}" preload="metadata"{% if trial.response != 'transcription' %} controls{% else %} id="once-audio" hidden{% endif %}>
                <source src="{{ source | e }}">
            </audio>
        </section>
        {% endfor %}
    </div>
    <fieldset>
        <legend class="col-form-label"><strong>{{ trial.question }}</strong></legend>
        {% if trial.response == 'transcription' %}
        <label for="transcription">Ce que vous avez compris. Écrivez « incompris » si vous n’avez rien compris.</label>
        <input id="transcription" type="text" name="answer" maxlength="240" required
               autocomplete="off" autocapitalize="off" spellcheck="false">
        {% elif trial.response == 'rating' %}
        {% for value, label in [(1, 'Très difficile'), (2, 'Difficile'), (3, 'Moyennement facile'), (4, 'Facile'), (5, 'Très facile')] %}
        <label class="choice"><input type="radio" name="answer" value="{{ value }}" required>{{ value }} — {{ label }}</label>
        {% endfor %}
        {% else %}
        {% for key, label, source, mime in audio if key != 'reference' %}
        <label class="choice"><input type="radio" name="answer" value="{{ key }}" required>{{ label }}</label>
        {% endfor %}
        <label class="choice"><input type="radio" name="answer" value="tie" required>Équivalents</label>
        {% if trial.allow_unjudgeable %}
        <label class="choice"><input type="radio" name="answer" value="unjudgeable" required>Impossible à juger</label>
        {% endif %}
        {% endif %}
    </fieldset>
    <button type="submit"{% if trial.response == 'transcription' %} disabled{% endif %}>Valider et continuer</button>
    {% if trial.response == 'transcription' %}
    <noscript><p>Activez JavaScript pour réaliser cet essai d’écoute unique.</p></noscript>
    {% endif %}
</form>
{% endif %}
{% endblock %}
{% block scripts %}
{% if get_variable('trial').response == 'transcription' and not get_variable('missing_audio') %}
<script>
(() => {
    const form = document.getElementById('campaign-trial');
    const audio = document.getElementById('once-audio');
    const play = document.getElementById('play-once');
    const status = document.getElementById('once-status');
    const submit = form.querySelector('button[type="submit"]');
    const key = 'flexeval-listened-' + form.elements.trial_token.value;

    function showPlayed() {
        play.disabled = true;
        submit.disabled = false;
        status.textContent = 'Écoute terminée. Écrivez ce que vous avez compris.';
    }

    if (sessionStorage.getItem(key)) showPlayed();
    play.addEventListener('click', async () => {
        play.disabled = true;
        try {
            await audio.play();
            status.textContent = 'Lecture en cours…';
        } catch {
            status.textContent = 'La lecture a échoué. Réessayez.';
            play.disabled = false;
        }
    });
    audio.addEventListener('ended', () => {
        sessionStorage.setItem(key, '1');
        showPlayed();
    });
    audio.addEventListener('error', () => {
        status.textContent = 'Le fichier audio ne peut pas être lu.';
    });
})();
</script>
{% endif %}
{% endblock %}
