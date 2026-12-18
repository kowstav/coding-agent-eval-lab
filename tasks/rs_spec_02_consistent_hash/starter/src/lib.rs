pub struct HashRing;

impl HashRing {
    pub fn new(_vnodes_per_node: usize) -> Self {
        Self
    }

    pub fn add_node(&mut self, _node_id: &str) {}

    pub fn remove_node(&mut self, _node_id: &str) {}

    pub fn get_node(&self, _key: &str) -> Option<&str> {
        None
    }
}
