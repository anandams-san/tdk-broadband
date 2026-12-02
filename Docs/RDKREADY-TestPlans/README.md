# RDKREADY Test Plan Template

## Test Bed Configuration Requirements

Document the test bed needed to execute the plan:

- Client devices and required number of clients
- Additional components (Example - Packet analyzer module)
- Any other specific dependencies for the test module (in addition to the default setup)

### New Test Bed Configuration Variables

List any test-specific variables that must be introduced in the test bed configuration. 

| Variable name | Description / purpose | Value or source |
|---|---|---|
| `<NEW_VARIABLE_NAME>` | `<What the test uses this variable for>` | `<Value, default, or populated by user>` | 
| `<NEW_VARIABLE_NAME>` | `<What the test uses this variable for>` | `<Value, default, or populated by user` | 

## Test Case Count Summary

| Test subsection | Count |
|---|---:|
| Automatable tests | `<count>` |
| Advanced/Manual intervention tests | `<count>` |

## Test Subsections

### Automatable tests

<Add automatable test cases here using the reusable test case template below.>

### Advanced/Manual intervention tests

<Add test cases requiring advanced or manual intervention here using the reusable test case template below.>

## Reusable Test Case Template

Use the template below when creating a test plan in this folder. Replace each placeholder with test-specific details, add or remove steps and list items as needed, and ensure the expected results are measurable. Include any setup and
cleanup needed to leave the DUT and clients in a known state.

```markdown
# Test Case ID: <UNIQUE-ID>
# Test Case : <Short, test description>

# Objective

<Describe what the test verifies and the intended outcome.>

# Preconditions

1. DUT is running an RDK-B image and is fully booted.
2. Access to the DUT management interface is available.
3. <Required test equipment, clients, connections, or configuration>
4. <Existing values or setup that must be recorded before the test>

# Test Steps

## Step 1

<Describe the action to perform, including the interface, command, or
parameters when applicable.>

## Step 2

<Describe the next action and how to observe or verify its result.>

## Step 3

<Restore any configuration changed during the test and release test resources.>

# Expected Results

1. <State the measurable result expected from the test actions.>
2. <State expected DUT/client behavior and any values or ranges to verify.>
3. <Confirm that configuration and resources are restored as required.>

# Post Condition

1. <Describe the DUT and client state after the test completes.>
2. <Describe any configuration, connectivity, or resources that must be restored.>
```
