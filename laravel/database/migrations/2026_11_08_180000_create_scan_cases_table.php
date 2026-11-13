<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void
    {
        Schema::create('scan_cases', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->uuid('capture_id')->unique();
            $table->string('title', 120);
            $table->string('scan_type', 30);
            $table->string('threat_level', 30);
            $table->longText('snapshot');
            $table->string('snapshot_sha256', 64);
            $table->timestamps();
            $table->index(['user_id', 'created_at']);
        });
    }
    public function down(): void { Schema::dropIfExists('scan_cases'); }
};
