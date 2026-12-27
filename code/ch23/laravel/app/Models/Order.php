<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Order extends Model
{
    protected $guarded = [];

    protected $casts = ['promised_on' => 'date:Y-m-d'];

    public function getRouteKeyName(): string
    {
        return 'number';
    }
}
