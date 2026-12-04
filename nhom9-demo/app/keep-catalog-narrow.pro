-keep,allowobfuscation class vn.nhom9.baotri.catalog.DeviceInput {
    public <init>();
}
-keep,allowobfuscation class vn.nhom9.baotri.catalog.PointInput {
    public <init>();
}
-keepclassmembers class vn.nhom9.baotri.catalog.DeviceInput {
    public java.lang.String id;
    public java.lang.String name;
    public java.lang.String location;
}
-keepclassmembers class vn.nhom9.baotri.catalog.PointInput {
    public java.lang.String id;
    public java.lang.String label;
}
