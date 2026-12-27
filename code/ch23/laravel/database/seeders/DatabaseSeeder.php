<?php

namespace Database\Seeders;

use App\Models\Customer;
use Illuminate\Database\Seeder;

/** Invented customers and orders. */
class DatabaseSeeder extends Seeder
{
    public function run(): void
    {
        $rahima = Customer::create(
            ['code' => 'C-1001', 'name' => 'Rahima', 'phone' => '01700-000001']);
        $sajid = Customer::create(
            ['code' => 'C-1002', 'name' => 'Sajid', 'phone' => '01700-000002']);
        $rahima->orders()->createMany([
            ['number' => 'SD-50101', 'item' => 'school bag', 'total' => 1450,
                'status' => 'shipped', 'promised_on' => '2026-12-28',
                'delivery_address' => 'House 12, Road 4, Mirpur, Dhaka'],
            ['number' => 'SD-50102', 'item' => 'pressure cooker', 'total' => 2300,
                'status' => 'on_hold', 'promised_on' => null,
                'delivery_address' => 'House 12, Road 4, Mirpur, Dhaka',
                'internal_note' => 'Fraud check: phone number seen on 3 refund claims'],
        ]);
        $sajid->orders()->create(
            ['number' => 'SD-50201', 'item' => 'wall clock', 'total' => 760,
                'status' => 'delivered', 'promised_on' => '2026-12-20',
                'delivery_address' => 'Shaheb Bazar, Rajshahi']);
    }
}
