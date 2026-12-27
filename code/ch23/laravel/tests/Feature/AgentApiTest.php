<?php

namespace Tests\Feature;

use App\Models\ServiceAccount;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class AgentApiTest extends TestCase
{
    use RefreshDatabase;

    protected bool $seed = true;

    private function token(array $abilities = ['orders:read'], $expires = null): string
    {
        $account = ServiceAccount::firstOrCreate(['name' => 'support-agent']);

        return $account->createToken('test', $abilities, $expires)->plainTextToken;
    }

    public function test_own_order_is_returned(): void
    {
        $this->withToken($this->token())
            ->getJson('/api/v1/customers/C-1001/orders/SD-50101')
            ->assertOk()->assertJsonPath('data.status', 'shipped');
    }

    public function test_order_of_another_customer_is_not_found(): void
    {
        $this->withToken($this->token())
            ->getJson('/api/v1/customers/C-1001/orders/SD-50201')->assertNotFound();
    }

    public function test_missing_wrong_and_expired_tokens_are_refused(): void
    {
        $url = '/api/v1/customers/C-1001/orders/SD-50101';
        $this->getJson($url)->assertUnauthorized();
        $this->withToken('1|wrong')->getJson($url)->assertUnauthorized();
        $old = $this->token(expires: now()->subMinute());
        $this->withToken($old)->getJson($url)->assertUnauthorized();
    }

    public function test_read_token_cannot_cancel(): void
    {
        $this->withToken($this->token())
            ->postJson('/api/v1/customers/C-1001/orders/SD-50101/cancel')
            ->assertForbidden();
    }

    public function test_every_call_is_in_the_audit_log(): void
    {
        $this->withToken($this->token())->withHeader('X-Request-Id', 'run-1')
            ->getJson('/api/v1/customers/C-1001/orders/SD-50201');
        $row = DB::table('api_audits')->first();
        $this->assertSame(
            ['support-agent', 'C-1001', 404, 'run-1'],
            [$row->account, $row->acting_for, (int) $row->status, $row->request_id]);
    }

    public function test_token_with_all_abilities_is_not_created(): void
    {
        $this->artisan('agent:token x')->assertFailed();
        $this->artisan('agent:token x --ability=*')->assertFailed();
        $this->artisan('agent:token x --ability=orders:read')->assertSuccessful();
    }
}
