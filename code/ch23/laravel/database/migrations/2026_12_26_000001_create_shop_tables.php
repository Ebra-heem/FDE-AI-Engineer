<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('service_accounts', function (Blueprint $table) {
            $table->id();
            $table->string('name')->unique();
            $table->timestamps();
        });
        Schema::create('customers', function (Blueprint $table) {
            $table->id();
            $table->string('code', 12)->unique();
            $table->string('name');
            $table->string('phone', 20);
            $table->timestamps();
        });
        Schema::create('orders', function (Blueprint $table) {
            $table->id();
            $table->string('number', 12)->unique();
            $table->foreignId('customer_id')->constrained();
            $table->string('item');
            $table->unsignedInteger('total');
            $table->string('status', 20);
            $table->date('promised_on')->nullable();
            $table->string('delivery_address');
            $table->string('internal_note')->nullable();
            $table->timestamps();
        });
        Schema::create('api_audits', function (Blueprint $table) {
            $table->id();
            $table->string('account')->nullable();
            $table->string('acting_for', 12)->nullable();
            $table->string('path');
            $table->unsignedSmallInteger('status');
            $table->string('request_id', 64)->nullable();
            $table->timestamp('created_at')->useCurrent();
        });
    }

    public function down(): void
    {
        foreach (['api_audits', 'orders', 'customers', 'service_accounts'] as $table) {
            Schema::dropIfExists($table);
        }
    }
};
