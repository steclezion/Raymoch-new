<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('company_insight_history', function (Blueprint $table): void {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete();
            $table->foreignId('company_id')->constrained()->cascadeOnDelete();
            $table->text('question');
            $table->longText('answer');
            $table->timestamp('created_at');
            $table->index(['user_id', 'company_id', 'id']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('company_insight_history');
    }
};
