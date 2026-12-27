<?php

namespace Tests\Feature;

use App\Services\AiAnswers;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;

class AiAnswersTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        config(['services.ai' => ['url' => 'http://ai.test', 'token' => 'secret']]);
        Http::preventStrayRequests();
    }

    public function test_it_sends_the_token_and_returns_the_answer(): void
    {
        Http::fake(['ai.test/*' => Http::response(['answer' => 'Within 7 days.'])]);

        $this->assertSame('Within 7 days.', (new AiAnswers)->answer('Refund?'));
        Http::assertSent(fn ($request) => $request->hasHeader('Authorization', 'Bearer secret')
            && $request['question'] === 'Refund?');
    }

    public function test_a_failure_becomes_null(): void
    {
        Http::fake(['ai.test/*' => Http::response(['detail' => 'x'], 503)]);

        $this->assertNull((new AiAnswers)->answer('Refund?'));
    }

    public function test_a_connection_problem_becomes_null(): void
    {
        Http::fake(['ai.test/*' => Http::failedConnection()]);

        $this->assertNull((new AiAnswers)->answer('Refund?'));
    }
}
