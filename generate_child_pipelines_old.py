import os
import sys
import yaml

def generate_child_pipelines(capsules_file_path):
    """
    Generate child pipeline configurations for each capsule/sequence.
    """
    if not os.path.exists(capsules_file_path):
        print(f"Error: Capsules file {capsules_file_path} not found!")
        sys.exit(1)
    
    with open(capsules_file_path, 'r') as f:
        sequence_paths = [line.strip() for line in f if line.strip()]
    
    # Expand folder paths to individual capsules
    expanded_paths = []
    for path in sequence_paths:
        if path.endswith('/'):
            # This is a folder, get all subfolders inside it
            if os.path.exists(path):
                subfolders = []
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    if os.path.isdir(item_path) and not item.startswith('extracted'):
                        # Add the subfolder path (without trailing slash for consistency)
                        subfolders.append(item_path)
                
                # Sort for consistent ordering
                subfolders.sort()
                expanded_paths.extend(subfolders)
                print(f"Expanded folder {path} to {len(subfolders)} subfolders: {subfolders}")
            else:
                print(f"Warning: Folder {path} does not exist, skipping")
        else:
            # This is a single capsule path
            expanded_paths.append(path)
    
    child_pipelines = []
    
    # Read config variables to pass to child pipelines
    config_vars = {}
    try:
        with open('configs/config.env', 'r') as f:
            for line in f:
                line = line.strip()
                if line and '=' in line:
                    key, value = line.split('=', 1)
                    config_vars[key] = value
        print(f"Loaded {len(config_vars)} config variables: {list(config_vars.keys())}")
    except FileNotFoundError:
        print("Warning: configs/config.env not found, child pipelines may not have all variables")
    
    for i, sequence_path in enumerate(expanded_paths):
        # Create a unique identifier for each child pipeline
        sequence_name = os.path.basename(sequence_path.rstrip('/'))
        
        # Combine sequence path with config variables
        pipeline_variables = {
            'SEQUENCE_PATH': sequence_path,
            **config_vars
        }
        
        # Allow up to 20 concurrent pipelines using round-robin resource groups
        resource_group_id = (i % 20) + 1
        
        child_pipeline = {
            'trigger': {
                'include': '.gitlab-ci-child.yml',
                'strategy': 'depend'
            },
            'variables': pipeline_variables,
            'resource_group': f'sophia_server_slot_{resource_group_id}'
        }
        child_pipelines.append((f'child_pipeline_{i+1}', child_pipeline))
    
    return child_pipelines

def main():
    capsules_file_path = os.environ.get('CAPSULES_FILE_PATH')
    if not capsules_file_path:
        print("Error: CAPSULES_FILE_PATH environment variable not set!")
        sys.exit(1)
    
    child_pipelines = generate_child_pipelines(capsules_file_path)
    
    # Create a dynamic pipeline configuration
    dynamic_config = {
        'stages': ['trigger_children'],
    }
    
    for pipeline_name, pipeline_config in child_pipelines:
        dynamic_config[pipeline_name] = {
            'stage': 'trigger_children',
            **pipeline_config
        }
    
    # Write the dynamic configuration to a file
    with open('.gitlab-ci-dynamic.yml', 'w') as f:
        yaml.dump(dynamic_config, f, default_flow_style=False)
    
    print(f"Generated {len(child_pipelines)} child pipeline configurations")
    for pipeline_name, _ in child_pipelines:
        print(f"  - {pipeline_name}")

if __name__ == '__main__':
    main()
