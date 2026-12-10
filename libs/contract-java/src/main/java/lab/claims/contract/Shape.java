package lab.claims.contract;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.RecordComponent;
import java.util.List;

/** CON-1: a record read from JSON has every required component; only {@link Opt} components may be absent. */
final class Shape {
    private Shape() {}

    static void requireComplete(Object value, String path) {
        if (value instanceof List<?> list) {
            for (int i = 0; i < list.size(); i++) {
                requireComplete(list.get(i), path + "[" + i + "]");
            }
        } else if (value != null && value.getClass().isRecord()) {
            for (RecordComponent c : value.getClass().getRecordComponents()) {
                Object part = read(value, c);
                if (part == null && !c.isAnnotationPresent(Opt.class)) {
                    throw new IllegalArgumentException("CON-1: required field missing: " + path + "." + c.getName());
                }
                requireComplete(part, path + "." + c.getName());
            }
        }
    }

    private static Object read(Object record, RecordComponent component) {
        try {
            return component.getAccessor().invoke(record);
        } catch (IllegalAccessException | InvocationTargetException e) {
            throw new IllegalStateException(e);
        }
    }
}
