<?php

// config/assistant.php
return [
    'prompt_file' => env(
        'ASSISTANT_PROMPT',
        base_path('../code/ch28/prompts/live.txt'),
    ),
    'baseline_file' => env(
        'ASSISTANT_BASELINE',
        base_path('../code/ch28/baseline.json'),
    ),
];
