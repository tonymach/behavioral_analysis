# Documentation Audit & Cleanup Guide

**Date:** 2025-10-01
**Purpose:** Identify redundant/outdated docs after creating comprehensive references

---

## ✅ PRIMARY REFERENCE DOCS (Keep & Use)

### Core References (Most Important)
1. **COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md** ⭐⭐⭐
   - **Status:** CURRENT - Use this as main reference
   - **Contains:** Full game flow, Unity code, all event types with real examples, eye tracking
   - **Replaces:** GAME_FLOW.md, docs/event_breakdown.md (partially)

2. **TASK_CONFIGURATION_GUIDE.md** ⭐⭐⭐
   - **Status:** CURRENT - Use for task complexity analysis
   - **Contains:** Scenario encoding, bird count logic, BirdBathShape meanings

3. **ANALYSIS_ROADMAP.md** ⭐⭐⭐
   - **Status:** CURRENT - Implementation planning
   - **Contains:** 12 prioritized analyses, estimates, quick wins

4. **QUESTIONNAIRE_DATA_DICTIONARY.md** ⭐⭐⭐
   - **Status:** CURRENT - Questionnaire reference
   - **Contains:** All assessment measures, scoring, correlation opportunities

### Dashboard & Usage
5. **DASHBOARD_README.md** ⭐⭐
   - **Status:** CURRENT - User guide
   - **Keep:** Dashboard usage instructions

6. **CV_DATA_SCIENCE_SKILLS.md** ⭐⭐
   - **Status:** CURRENT - Portfolio document
   - **Keep:** Skills demonstration for job applications

7. **README.md** (root) ⭐⭐
   - **Status:** CURRENT - Project overview
   - **Keep:** Main project README

---

## 📦 LEGACY DOCS (Consider Archiving)

### Redundant with COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md

**GAME_FLOW.md**
- **Status:** OUTDATED - Superseded by COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md
- **Issue:** Missing Unity code, no real event examples, no eye tracking
- **Action:** ARCHIVE or DELETE
- **Reason:** All content now in comprehensive guide with more detail

**COMPLETE_DOCUMENTATION.md**
- **Status:** OUTDATED - Generic overview, missing new discoveries
- **Issue:** Doesn't include Type 10 task complexity data, eye tracking details
- **Action:** ARCHIVE or DELETE
- **Reason:** COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md is more comprehensive

**docs/event_breakdown.md**
- **Status:** PARTIALLY OUTDATED - Good frequency info, but missing context
- **Issue:** Only shows FAR6/I1 frequencies, no Unity code context
- **Action:** KEEP for historical reference (shows event counts)
- **Reason:** Still useful for understanding event distribution

### Potentially Outdated Planning Docs

**COMPREHENSIVE_TEST_PLAN.md**
- **Status:** UNKNOWN - Check if still relevant
- **Action:** Review and compare with ANALYSIS_ROADMAP.md
- **Decision:** Keep if different from roadmap, else archive

**TEST_PLAN.md**
- **Status:** UNKNOWN - May overlap with COMPREHENSIVE_TEST_PLAN.md
- **Action:** Review for redundancy
- **Decision:** Merge or archive

**CRITICAL_ANALYSIS.md**
- **Status:** UNKNOWN - Check content
- **Action:** Review - may have useful insights
- **Decision:** Keep if has unique analysis, else archive

### Implementation Status Docs (docs/ folder)

**docs/IMPLEMENTATION_STATUS.md**
- **Status:** POTENTIALLY OUTDATED - Check if reflects current state
- **Action:** Update or archive
- **Decision:** Update with dashboard status or remove

**docs/comprehensive_implementation_plan.md**
- **Status:** POTENTIALLY OUTDATED - May overlap with ANALYSIS_ROADMAP.md
- **Action:** Compare with roadmap
- **Decision:** Archive if redundant

**docs/PIPELINE_WALKTHROUGH.md**
- **Status:** UNKNOWN - May be useful for understanding data flow
- **Action:** Review content
- **Decision:** Keep if explains pipeline architecture

**docs/HOW_IT_WORKS_SIMPLE.md**
- **Status:** UNKNOWN - May be good for newcomers
- **Action:** Review for simplicity/clarity
- **Decision:** Keep if it's a good intro doc

**docs/capabilities_summary.md**
- **Status:** POTENTIALLY OUTDATED
- **Action:** Check if superseded by roadmap
- **Decision:** Archive if redundant

**docs/analysis_summary.md**
- **Status:** POTENTIALLY OUTDATED
- **Action:** Check if in roadmap
- **Decision:** Merge into roadmap or archive

**docs/timeseries_analysis_plan.md**
- **Status:** UNKNOWN - May be specialized plan
- **Action:** Review for unique content
- **Decision:** Keep if detailed plan, else merge into roadmap

**docs/magic_leap_analysis_technical_doc.md**
- **Status:** UNKNOWN - May have Magic Leap specific info
- **Action:** Review for hardware details
- **Decision:** Keep if has unique ML2 technical info

**docs/README.md**
- **Status:** UNKNOWN - Folder index?
- **Action:** Check if useful navigation
- **Decision:** Update or remove

**tests/README.md**
- **Status:** CURRENT if describes test structure
- **Action:** Keep
- **Decision:** Needed for test documentation

---

## 🗑️ RECOMMENDED CLEANUP ACTIONS

### Immediate Actions

**1. DELETE (Fully Superseded)**
```bash
# These are completely replaced by COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md
rm GAME_FLOW.md
rm COMPLETE_DOCUMENTATION.md
```

**2. ARCHIVE (Move to archive/ folder)**
```bash
mkdir -p archive/old_docs
mv COMPREHENSIVE_TEST_PLAN.md archive/old_docs/
mv TEST_PLAN.md archive/old_docs/
mv CRITICAL_ANALYSIS.md archive/old_docs/
mv docs/comprehensive_implementation_plan.md archive/old_docs/
mv docs/capabilities_summary.md archive/old_docs/
mv docs/analysis_summary.md archive/old_docs/
```

**3. KEEP (Still Useful)**
- docs/event_breakdown.md (event frequency reference)
- docs/PIPELINE_WALKTHROUGH.md (if has pipeline architecture)
- docs/HOW_IT_WORKS_SIMPLE.md (if good intro)
- docs/magic_leap_analysis_technical_doc.md (if hardware specific)
- docs/timeseries_analysis_plan.md (if specialized)

### Review Needed

Check these manually before deciding:
- [ ] COMPREHENSIVE_TEST_PLAN.md - Compare with ANALYSIS_ROADMAP.md
- [ ] TEST_PLAN.md - Check for unique test info
- [ ] CRITICAL_ANALYSIS.md - Look for insights not in roadmap
- [ ] docs/IMPLEMENTATION_STATUS.md - Update or remove
- [ ] docs/PIPELINE_WALKTHROUGH.md - Keep if architecture doc
- [ ] docs/HOW_IT_WORKS_SIMPLE.md - Keep if good intro
- [ ] docs/timeseries_analysis_plan.md - Keep if detailed plan

---

## 📋 MASTER DOCUMENT HIERARCHY

**For Context Window Recovery, Read in This Order:**

1. **README.md** - Project overview
2. **COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md** - Full game & data reference ⭐
3. **TASK_CONFIGURATION_GUIDE.md** - Task complexity details
4. **QUESTIONNAIRE_DATA_DICTIONARY.md** - Assessment measures
5. **ANALYSIS_ROADMAP.md** - What to build next
6. **DASHBOARD_README.md** - How to use dashboard

**Ignore everything else on first read.**

---

## 🔄 UPDATE RECOMMENDATIONS

### Create Archive Structure
```bash
mkdir -p archive/{old_docs,old_scripts,deprecated}

# Move superseded docs
mv GAME_FLOW.md archive/deprecated/
mv COMPLETE_DOCUMENTATION.md archive/deprecated/

# Move old planning docs
mv COMPREHENSIVE_TEST_PLAN.md archive/old_docs/
mv TEST_PLAN.md archive/old_docs/
# ... (continue as decided)
```

### Update README.md
Add section pointing to master docs:
```markdown
## 📚 Documentation

**Primary References (Read These First):**
- [Complete Game Mechanics & Data Guide](COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md) - Full reference
- [Task Configuration Guide](TASK_CONFIGURATION_GUIDE.md) - Task complexity
- [Analysis Roadmap](ANALYSIS_ROADMAP.md) - Implementation plan
- [Questionnaire Dictionary](QUESTIONNAIRE_DATA_DICTIONARY.md) - Assessment data

**Dashboard:**
- [Dashboard README](DASHBOARD_README.md) - Usage guide
- [Data Science Skills](CV_DATA_SCIENCE_SKILLS.md) - Portfolio doc
```

---

## ✅ FINAL RECOMMENDATION

**Keep Only:**
1. COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md ⭐
2. TASK_CONFIGURATION_GUIDE.md ⭐
3. ANALYSIS_ROADMAP.md ⭐
4. QUESTIONNAIRE_DATA_DICTIONARY.md ⭐
5. DASHBOARD_README.md
6. CV_DATA_SCIENCE_SKILLS.md
7. README.md
8. docs/event_breakdown.md (frequency reference)
9. docs/magic_leap_analysis_technical_doc.md (if has unique ML2 info)
10. tests/README.md

**Archive:**
- Everything else in docs/ folder (after review)
- GAME_FLOW.md → archive/deprecated/
- COMPLETE_DOCUMENTATION.md → archive/deprecated/
- All TEST_PLAN variants → archive/old_docs/

**Result:** Clean, minimal documentation set with clear hierarchy

---

**Created:** 2025-10-01
**Purpose:** Cleanup redundant documentation after creating comprehensive references
