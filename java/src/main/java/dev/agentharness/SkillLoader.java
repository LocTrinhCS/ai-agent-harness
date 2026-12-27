package dev.agentharness;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.stream.Stream;

/** Loads SKILL.md markdown instruction packs and matches triggers against user prompts. */
public class SkillLoader {
    private final List<Types.Skill> skills = new ArrayList<>();

    public void add(Types.Skill skill) {
        skills.add(skill);
    }

    public Types.Skill loadFile(Path path) throws IOException {
        String raw = Files.readString(path, StandardCharsets.UTF_8);
        String[] lines = raw.replace("\r\n", "\n").split("\n", -1);

        Map<String, String> meta = new HashMap<>();
        String body = raw;
        if (lines.length >= 3 && "---".equals(lines[0].trim())) {
            int endIdx = -1;
            for (int i = 1; i < lines.length; i++) {
                if ("---".equals(lines[i].trim())) {
                    endIdx = i;
                    break;
                }
                int colon = lines[i].indexOf(':');
                if (colon > 0) {
                    String key = lines[i].substring(0, colon).trim().toLowerCase(Locale.ROOT);
                    String val = lines[i].substring(colon + 1).trim();
                    meta.put(key, val);
                }
            }
            if (endIdx != -1) {
                StringBuilder sb = new StringBuilder();
                for (int i = endIdx + 1; i < lines.length; i++) {
                    sb.append(lines[i]).append('\n');
                }
                body = sb.toString().trim();
            }
        }

        String name = meta.getOrDefault("name", "");
        if (name.isEmpty() && path.getParent() != null) {
            name = path.getParent().getFileName().toString();
        }
        String description = meta.getOrDefault("description", "");
        List<String> triggers = new ArrayList<>();
        for (String part : meta.getOrDefault("triggers", "").split(",")) {
            String t = part.trim().toLowerCase(Locale.ROOT);
            if (!t.isEmpty()) {
                triggers.add(t);
            }
        }

        Types.Skill skill =
                new Types.Skill(name, description, List.copyOf(triggers), body, path.toString());
        skills.add(skill);
        return skill;
    }

    public List<Types.Skill> loadDirectory(Path directory) throws IOException {
        List<Types.Skill> loaded = new ArrayList<>();
        if (!Files.exists(directory)) {
            return loaded;
        }
        List<Path> skillFiles;
        try (Stream<Path> walk = Files.walk(directory)) {
            skillFiles =
                    walk.filter(Files::isRegularFile)
                            .filter(p -> "SKILL.md".equals(p.getFileName().toString()))
                            .sorted()
                            .toList();
        }
        for (Path file : skillFiles) {
            loaded.add(loadFile(file));
        }
        return loaded;
    }

    public List<Types.Skill> match(String prompt) {
        String lowered = prompt.toLowerCase(Locale.ROOT);
        List<Types.Skill> matched = new ArrayList<>();
        for (Types.Skill skill : skills) {
            for (String trigger : skill.triggers()) {
                if (lowered.contains(trigger)) {
                    matched.add(skill);
                    break;
                }
            }
        }
        return matched;
    }

    public List<Types.Skill> getSkills() {
        return List.copyOf(skills);
    }
}
