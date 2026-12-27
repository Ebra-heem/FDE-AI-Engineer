<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Laravel\Sanctum\HasApiTokens;

/** A program that calls the API. It has tokens, but no password and no login page. */
class ServiceAccount extends Authenticatable
{
    use HasApiTokens;

    protected $fillable = ['name'];
}
