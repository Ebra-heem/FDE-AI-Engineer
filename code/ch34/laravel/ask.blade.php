<!doctype html>
<meta charset="utf-8">
<title>Drutojan help desk</title>
<form id="form">
    <input name="question" maxlength="2000" required autofocus>
    <button>Ask</button>
</form>
<p id="answer" aria-live="polite"></p>
<script>
const form = document.getElementById('form');
const answer = document.getElementById('answer');

const show = {
    text: data => { answer.textContent += data.text; },   // textContent, never innerHTML
    replace: data => { answer.textContent = data.text; },
    failed: data => { answer.textContent += ' … ' + data.text; },
    done: () => {},
};

form.addEventListener('submit', async submitted => {
    submitted.preventDefault();
    answer.textContent = '';
    form.querySelector('button').disabled = true;
    let waiting = '', ended = false;
    try {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-TOKEN': '{{ csrf_token() }}',
            },
            body: JSON.stringify({question: form.question.value}),
        });
        if (!response.ok) throw new Error(response.status);
        const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
        for (let part; !(part = await reader.read()).done;) {
            waiting += part.value;
            const events = waiting.split('\n\n');
            waiting = events.pop();   // the last one may be only half here
            for (const event of events) {
                const found = event.match(/^event: (\w+)\ndata: (.*)$/s);
                if (!found) continue;
                show[found[1]]?.(JSON.parse(found[2]));
                ended = found[1] !== 'text';
            }
        }
        if (!ended) throw new Error('the connection was cut');
    } catch (error) {
        show.failed({text: 'Please try again.'});
    }
    form.querySelector('button').disabled = false;
});
</script>
