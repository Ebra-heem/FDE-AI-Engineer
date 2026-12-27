<?php

namespace App\Http\Controllers;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Request;
use Illuminate\Http\StreamedEvent;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Symfony\Component\HttpFoundation\StreamedResponse;

class AnswerStreamController extends Controller
{
    /** Pass the events of the AI service on to the browser as they arrive. */
    public function __invoke(Request $request): StreamedResponse
    {
        $question = $request->validate(['question' => 'required|string|max:2000'])['question'];

        return response()->eventStream(function () use ($question) {
            $finished = false;
            try {
                $body = Http::baseUrl(config('services.ai.url'))
                    ->withToken(config('services.ai.token'))
                    ->withOptions(['stream' => true, 'read_timeout' => 8])
                    ->connectTimeout(3)
                    ->timeout(45)
                    ->post('/v1/answers/stream', ['question' => $question])
                    ->throw()
                    ->toPsrResponse()
                    ->getBody();

                foreach ($this->events($body) as [$name, $data]) {
                    $finished = in_array($name, ['done', 'replace', 'failed'], true);
                    yield new StreamedEvent(event: $name, data: $data);
                }
            } catch (ConnectionException|\RuntimeException $error) {
                Log::warning('AI stream failed', ['error' => $error::class]);
            }
            if (! $finished) {
                yield new StreamedEvent('failed', ['text' => 'Please try again.']);
            }
        }, endStreamWith: null);
    }

    /** @return \Generator<array{string, array}> one [name, data] for each event */
    private function events($body): \Generator
    {
        $waiting = '';
        while (! $body->eof()) {
            $waiting .= $body->read(1024);
            while (($end = strpos($waiting, "\n\n")) !== false) {
                $event = substr($waiting, 0, $end);
                $waiting = substr($waiting, $end + 2);
                if (preg_match('/^event: (\w+)\ndata: (.+)$/', $event, $part)) {
                    yield [$part[1], json_decode($part[2], true)];
                }
            }
        }
    }
}
