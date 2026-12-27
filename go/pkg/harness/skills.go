package harness

import (
	"io/fs"
	"os"
	"path/filepath"
	"strings"
)

// SkillLoader loads SKILL.md files and matches triggers against prompts.
type SkillLoader struct {
	skills []Skill
}

// NewSkillLoader creates an empty SkillLoader.
func NewSkillLoader() *SkillLoader {
	return &SkillLoader{}
}

// Add registers a pre-constructed Skill.
func (l *SkillLoader) Add(skill Skill) {
	l.skills = append(l.skills, skill)
}

// LoadFile parses and registers a single SKILL.md file.
func (l *SkillLoader) LoadFile(path string) (Skill, error) {
	rawBytes, err := os.ReadFile(path)
	if err != nil {
		return Skill{}, err
	}
	meta, body := parseFrontmatter(string(rawBytes))
	name := meta["name"]
	if name == "" {
		name = filepath.Base(filepath.Dir(path))
	}
	var triggers []string
	for _, part := range strings.Split(meta["triggers"], ",") {
		trimmed := strings.ToLower(strings.TrimSpace(part))
		if trimmed != "" {
			triggers = append(triggers, trimmed)
		}
	}
	skill := Skill{
		Name:        name,
		Description: meta["description"],
		Triggers:    triggers,
		Body:        strings.TrimSpace(body),
		SourcePath:  path,
	}
	l.skills = append(l.skills, skill)
	return skill, nil
}

// LoadDirectory recursively loads every SKILL.md under dir.
func (l *SkillLoader) LoadDirectory(dir string) ([]Skill, error) {
	var loaded []Skill
	err := filepath.WalkDir(dir, func(path string, d fs.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		if !d.IsDir() && d.Name() == "SKILL.md" {
			skill, err := l.LoadFile(path)
			if err != nil {
				return err
			}
			loaded = append(loaded, skill)
		}
		return nil
	})
	return loaded, err
}

// Match returns all loaded skills whose trigger matches prompt (case-insensitive).
func (l *SkillLoader) Match(prompt string) []Skill {
	lowered := strings.ToLower(prompt)
	var matched []Skill
	for _, skill := range l.skills {
		for _, trigger := range skill.Triggers {
			if strings.Contains(lowered, trigger) {
				matched = append(matched, skill)
				break
			}
		}
	}
	return matched
}

// Skills returns a copy of all loaded skills.
func (l *SkillLoader) Skills() []Skill {
	out := make([]Skill, len(l.skills))
	copy(out, l.skills)
	return out
}

func parseFrontmatter(content string) (map[string]string, string) {
	lines := strings.Split(strings.ReplaceAll(content, "\r\n", "\n"), "\n")
	if len(lines) < 3 || strings.TrimSpace(lines[0]) != "---" {
		return map[string]string{}, content
	}
	meta := make(map[string]string)
	endIdx := -1
	for i := 1; i < len(lines); i++ {
		if strings.TrimSpace(lines[i]) == "---" {
			endIdx = i
			break
		}
		if k, v, ok := strings.Cut(lines[i], ":"); ok {
			meta[strings.ToLower(strings.TrimSpace(k))] = strings.TrimSpace(v)
		}
	}
	if endIdx == -1 {
		return map[string]string{}, content
	}
	return meta, strings.Join(lines[endIdx+1:], "\n")
}
